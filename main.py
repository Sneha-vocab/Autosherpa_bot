from fastapi import FastAPI, Request, Response, HTTPException, Header
from contextlib import asynccontextmanager
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import hmac
import hashlib
import os
from typing import Optional
import uvicorn
from dotenv import load_dotenv
from intent_service import (
    IntentExtractionError,
    IntentResult,
    ResponseGenerationError,
    extract_intent,
    generate_response,
    is_car_related,
)
from conversation_state import conversation_manager
from browse_car_flow import handle_browse_car_flow
from database import car_db

# Load environment variables
load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - startup and shutdown."""
    # Startup
    if car_db:
        try:
            await car_db.init_schema()
            print("✓ Database schema initialized")
        except Exception as e:
            print(f"⚠ Database initialization error: {e}")
    
    yield
    
    # Shutdown
    if car_db:
        try:
            await car_db.close()
            print("✓ Database connections closed")
        except Exception as e:
            print(f"⚠ Database shutdown error: {e}")


app = FastAPI(title="WhatsApp Webhook API", version="1.0.0", lifespan=lifespan)

# Configuration from environment variables
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "your_verify_token_here")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")  # For signature verification
APP_SECRET = os.getenv("APP_SECRET", "")  # Meta App Secret


class WhatsAppMessage(BaseModel):
    """Model for incoming WhatsApp messages"""
    pass


@app.get("/")
async def root():
    """Health check endpoint"""
    return {"status": "ok", "message": "WhatsApp Webhook API is running"}


@app.get("/webhook")
async def verify_webhook(
    request: Request,
    hub_mode: Optional[str] = None,
    hub_challenge: Optional[str] = None,
    hub_verify_token: Optional[str] = None
):
    """
    Webhook verification endpoint
    Meta will call this endpoint to verify your webhook during setup
    """
    # Get query parameters
    mode = hub_mode or request.query_params.get("hub.mode")
    token = hub_verify_token or request.query_params.get("hub.verify_token")
    challenge = hub_challenge or request.query_params.get("hub.challenge")

    # Verify the token
    if mode == "subscribe" and token == VERIFY_TOKEN:
        print("Webhook verified successfully!")
        return Response(content=challenge, status_code=200)
    else:
        print(f"Webhook verification failed. Mode: {mode}, Token match: {token == VERIFY_TOKEN}")
        raise HTTPException(status_code=403, detail="Verification failed")


def verify_signature(payload: bytes, signature: str) -> bool:
    """
    Verify the webhook signature from Meta
    This ensures the request is actually from Meta
    """
    if not WEBHOOK_SECRET:
        # If no secret is configured, skip verification (not recommended for production)
        return True
    
    # Calculate expected signature
    expected_signature = hmac.new(
        WEBHOOK_SECRET.encode('utf-8'),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    # Meta sends signature as "sha256=<hash>"
    received_signature = signature.replace("sha256=", "") if signature else ""
    
    return hmac.compare_digest(expected_signature, received_signature)


@app.post("/webhook")
async def webhook_handler(request: Request, x_hub_signature_256: Optional[str] = Header(None)):
    """
    Main webhook endpoint to receive WhatsApp messages and events.
    
    Flow: Meta WhatsApp API → POST /webhook → Parse JSON → Extract messages → Process
    
    See MESSAGE_FLOW_DOCUMENTATION.md for complete flow details.
    
    Expected payload structure:
    {
        "object": "whatsapp_business_account",
        "entry": [{
            "changes": [{
                "value": {
                    "messages": [...],
                    "statuses": [...]
                }
            }]
        }]
    }
    """
    import time
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n{'='*60}")
    print(f"📥 [webhook_handler] [{timestamp}] Received webhook request")
    print(f"📥 [webhook_handler] Method: {request.method}")
    print(f"📥 [webhook_handler] URL: {request.url}")
    print(f"📥 [webhook_handler] Headers: {dict(request.headers)}")
    
    try:
        # Read the raw body for signature verification
        body = await request.body()
        print(f"📥 [webhook_handler] Raw body length: {len(body)} bytes")
        print(f"📥 [webhook_handler] Raw body (first 500 chars): {body.decode('utf-8')[:500]}")
        
        # Verify signature if secret is configured
        if WEBHOOK_SECRET and x_hub_signature_256:
            if not verify_signature(body, x_hub_signature_256):
                print("❌ [webhook_handler] Invalid webhook signature")
                raise HTTPException(status_code=403, detail="Invalid signature")
            else:
                print("✅ [webhook_handler] Signature verified")
        else:
            print("⚠️ [webhook_handler] Signature verification skipped (no secret configured)")
        
        # Parse JSON payload
        import json
        data = json.loads(body.decode('utf-8'))
        print(f"📥 [webhook_handler] Parsed JSON keys: {list(data.keys())}")
        print(f"📥 [webhook_handler] Full payload: {json.dumps(data, indent=2)}")
        
        # Handle different types of webhook events
        if "object" in data:
            print(f"📥 [webhook_handler] Object type: {data.get('object')}")
            
            if data["object"] == "whatsapp_business_account":
                entries = data.get("entry", [])
                print(f"📥 [webhook_handler] Found {len(entries)} entry/entries")
                
                for idx, entry in enumerate(entries):
                    print(f"📥 [webhook_handler] Processing entry {idx+1}")
                    print(f"📥 [webhook_handler] Entry keys: {list(entry.keys())}")
                    
                    changes = entry.get("changes", [])
                    print(f"📥 [webhook_handler] Found {len(changes)} change(s)")
                    
                    for change_idx, change in enumerate(changes):
                        print(f"📥 [webhook_handler] Processing change {change_idx+1}")
                        print(f"📥 [webhook_handler] Change keys: {list(change.keys())}")
                        
                        value = change.get("value", {})
                        print(f"📥 [webhook_handler] Value keys: {list(value.keys())}")
                        
                        # Handle status updates (message delivery, read receipts, etc.)
                        if "statuses" in value:
                            statuses = value.get("statuses", [])
                            print(f"📥 [webhook_handler] Found {len(statuses)} status update(s)")
                            for status in statuses:
                                await handle_status_update(status)
                        
                        # Handle incoming messages - Robust message extraction with validation
                        messages = value.get("messages", [])
                        if messages and isinstance(messages, list):
                            print(f"📥 [webhook_handler] ✅ Found {len(messages)} message(s)!")
                            for msg_idx, message in enumerate(messages):
                                if not isinstance(message, dict):
                                    print(f"⚠️ [webhook_handler] Message {msg_idx+1} is not a dict, skipping")
                                    continue
                                
                                print(f"📥 [webhook_handler] Processing message {msg_idx+1}")
                                print(f"📥 [webhook_handler] Message keys: {list(message.keys())}")
                                print(f"📥 [webhook_handler] Message content: {json.dumps(message, indent=2)}")
                                
                                try:
                                    await handle_message(message, value.get("metadata", {}))
                                except Exception as msg_exc:
                                    print(f"❌ [webhook_handler] Error processing message {msg_idx+1}: {msg_exc}")
                                    import traceback
                                    traceback.print_exc()
                                    # Continue processing other messages
                        elif "messages" not in value:
                            print(f"⚠️ [webhook_handler] No 'messages' key in value. Available keys: {list(value.keys())}")
                        else:
                            print(f"⚠️ [webhook_handler] 'messages' key exists but is empty or invalid: {type(messages)}")
            else:
                print(f"⚠️ [webhook_handler] Unknown object type: {data.get('object')}")
        else:
            print(f"⚠️ [webhook_handler] No 'object' key in payload. Available keys: {list(data.keys())}")
        
        # Always return 200 to acknowledge receipt
        print(f"✅ [webhook_handler] Returning success response")
        print(f"{'='*60}\n")
        return JSONResponse(content={"status": "success"}, status_code=200)
    
    except json.JSONDecodeError as e:
        print(f"❌ [webhook_handler] Invalid JSON payload: {e}")
        print(f"❌ [webhook_handler] Body content: {body.decode('utf-8', errors='ignore')}")
        raise HTTPException(status_code=400, detail="Invalid JSON")
    except Exception as e:
        print(f"❌ [webhook_handler] Error processing webhook: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        # Still return 200 to prevent Meta from retrying
        return JSONResponse(content={"status": "error", "message": str(e)}, status_code=200)


async def handle_message(message: dict, metadata: dict):
    """
    Process incoming WhatsApp messages.
    
    Extracts message details (id, type, from, timestamp) and routes to appropriate handler.
    
    Flow: handle_message() → Extract fields → Route by type → process_text_message()
    
    See MESSAGE_FLOW_DOCUMENTATION.md for details.
    
    Args:
        message: Message dict from webhook payload
        metadata: Metadata dict from webhook payload
    """
    import json
    print(f"\n{'='*60}")
    print(f"📨 [handle_message] Processing message")
    print(f"📨 [handle_message] Full message dict: {json.dumps(message, indent=2)}")
    print(f"📨 [handle_message] Metadata: {json.dumps(metadata, indent=2)}")
    
    message_id = message.get("id")
    message_type = message.get("type")
    from_number = message.get("from")
    timestamp = message.get("timestamp")
    
    print(f"📨 [handle_message] Message ID: {message_id}")
    print(f"📨 [handle_message] From: {from_number}")
    print(f"📨 [handle_message] Type: {message_type}")
    print(f"📨 [handle_message] Timestamp: {timestamp}")
    
    if not message_type:
        print(f"❌ [handle_message] ERROR: No message type found! Message keys: {list(message.keys())}")
        return
    
    if not from_number:
        print(f"❌ [handle_message] ERROR: No 'from' field found!")
        return
    
    # Handle different message types with robust extraction
    if message_type == "text":
        # Robust text extraction with validation
        text_obj = message.get("text")
        if not isinstance(text_obj, dict):
            print(f"❌ [handle_message] ERROR: 'text' field is not a dict. Type: {type(text_obj)}")
            print(f"❌ [handle_message] Full message: {json.dumps(message, indent=2)}")
            return
        
        print(f"📨 [handle_message] Text object: {json.dumps(text_obj, indent=2)}")
        text_body = text_obj.get("body", "")
        
        # Validate text body
        if not text_body or not isinstance(text_body, str):
            print(f"❌ [handle_message] ERROR: Text body is empty or invalid!")
            print(f"❌ [handle_message] Text body type: {type(text_body)}, value: {repr(text_body)}")
            print(f"❌ [handle_message] Full message structure: {json.dumps(message, indent=2)}")
            return
        
        # Strip whitespace and validate length
        text_body = text_body.strip()
        if len(text_body) == 0:
            print(f"⚠️ [handle_message] Text body is empty after stripping")
            return
        
        if len(text_body) > 4096:  # WhatsApp message limit
            print(f"⚠️ [handle_message] Text body exceeds 4096 characters, truncating")
            text_body = text_body[:4096]
        
        print(f"📨 [handle_message] ✅ Extracted text body ({len(text_body)} chars): '{text_body[:100]}...'")
        
        # Process the text message
        try:
            print(f"📨 [handle_message] Calling process_text_message...")
            result = await process_text_message(from_number, text_body, message_id)
            print(f"📨 [handle_message] process_text_message completed: {result}")
        except Exception as proc_exc:
            print(f"❌ [handle_message] CRITICAL ERROR in process_text_message: {proc_exc}")
            import traceback
            traceback.print_exc()
            # Try to send error message to user
            try:
                error_msg = "I'm experiencing technical difficulties. Please try again in a moment."
                print(f"📨 [handle_message] Attempting to send error message to user...")
                result = await send_whatsapp_message(from_number, error_msg)
                if result is None:
                    print(f"⚠️ [handle_message] WARNING: Failed to send error message to {from_number}")
                else:
                    print(f"📨 [handle_message] Error message sent successfully")
            except Exception as send_err:
                print(f"❌ [handle_message] FAILED to send error message: {send_err}")
                import traceback
                traceback.print_exc()
    
    elif message_type == "image":
        image = message.get("image", {})
        image_id = image.get("id")
        caption = image.get("caption", "")
        print(f"Image ID: {image_id}")
        print(f"Caption: {caption}")
        # Add your image processing logic here
        await process_image_message(from_number, image_id, caption, message_id)
    
    elif message_type == "video":
        video = message.get("video", {})
        video_id = video.get("id")
        caption = video.get("caption", "")
        print(f"Video ID: {video_id}")
        print(f"Caption: {caption}")
        # Add your video processing logic here
    
    elif message_type == "audio":
        audio = message.get("audio", {})
        audio_id = audio.get("id")
        print(f"Audio ID: {audio_id}")
        # Add your audio processing logic here
    
    elif message_type == "document":
        document = message.get("document", {})
        document_id = document.get("id")
        filename = document.get("filename", "")
        print(f"Document ID: {document_id}")
        print(f"Filename: {filename}")
        # Add your document processing logic here
    
    elif message_type == "location":
        location = message.get("location", {})
        latitude = location.get("latitude")
        longitude = location.get("longitude")
        print(f"Location: {latitude}, {longitude}")
        # Add your location processing logic here
    
    elif message_type == "contacts":
        contacts = message.get("contacts", [])
        print(f"Contacts: {len(contacts)} contact(s)")
        # Add your contacts processing logic here
    
    else:
        print(f"Unsupported message type: {message_type}")
    
    print("=" * 30 + "\n")


async def handle_status_update(status: dict):
    """
    Process message status updates (sent, delivered, read, failed)
    """
    message_id = status.get("id")
    status_type = status.get("status")  # sent, delivered, read, failed
    recipient_id = status.get("recipient_id")
    timestamp = status.get("timestamp")
    
    print(f"\n=== Status Update ===")
    print(f"Message ID: {message_id}")
    print(f"Status: {status_type}")
    print(f"Recipient: {recipient_id}")
    print(f"Timestamp: {timestamp}")
    
    if status_type == "failed":
        error = status.get("errors", [])
        if error:
            print(f"Error: {error[0]}")
    
    print("=" * 20 + "\n")


def detect_intent_from_message(text: str, intent_result: IntentResult) -> Optional[str]:
    """
    Detect which flow intent the message indicates.
    Returns: 'browse_car', 'car_valuation', 'emi', or None
    """
    intent_lower = intent_result.intent.lower()
    text_lower = text.lower()
    
    # Check for browse_car intent FIRST (before valuation, as "buy" is more specific)
    browse_keywords = ["browse", "buy", "purchase", "looking for", "want to buy", "search", "find car", "shop", "shopping"]
    is_browse_intent = (
        "browse" in intent_lower or
        "buy" in intent_lower or
        "purchase" in intent_lower or
        "shop" in intent_lower or
        any(keyword in text_lower for keyword in browse_keywords)
    )
    if is_browse_intent:
        return "browse_car"
    
    # Check for EMI intent
    emi_keywords = ["emi", "loan", "installment", "finance", "down payment", "monthly payment", "monthly emi", "calculate emi"]
    is_emi_intent = (
        "emi" in intent_lower or
        ("loan" in intent_lower and "car" in text_lower) or
        "installment" in intent_lower or
        ("finance" in intent_lower and "car" in text_lower) or
        any(keyword in text_lower for keyword in emi_keywords)
    )
    if is_emi_intent:
        return "emi"
    
    # Check for car_valuation intent (more specific keywords to avoid false positives)
    valuation_keywords = ["value", "valuation", "worth", "resale", "sell my car", "how much is my car", "estimate", "appraise"]
    is_valuation_intent = (
        "value" in intent_lower or
        "valuation" in intent_lower or
        ("worth" in intent_lower and "car" in text_lower) or
        ("resale" in intent_lower or "resale" in text_lower) or
        ("sell" in intent_lower and "car" in text_lower) or
        ("estimate" in intent_lower and "car" in text_lower) or
        any(keyword in text_lower for keyword in valuation_keywords)
    )
    # Only match "price" if it's clearly about valuation, not buying
    if "price" in intent_lower or "price" in text_lower:
        # If "buy" or "purchase" is also present, it's browse_car, not valuation
        if "buy" not in text_lower and "purchase" not in text_lower:
            is_valuation_intent = True
    
    if is_valuation_intent:
        return "car_valuation"
    
    return None


def _looks_like_explicit_browse_request(message: Optional[str]) -> bool:
    """Return True if the user explicitly asks to browse/buy cars."""
    if not message:
        return False
    normalized = message.strip().lower()
    if not normalized:
        return False
    
    direct_keywords = [
        "browse car",
        "browse cars",
        "browse used car",
        "show me cars",
        "show used cars",
        "find cars",
        "find a car",
        "search cars",
        "car options",
        "car recommendations",
        "car listings",
        "need a car",
        "need car options",
        "looking for a car",
        "looking for cars",
        "looking to buy",
        "buy a car",
        "buy car",
        "buy used car",
    ]
    if any(keyword in normalized for keyword in direct_keywords):
        return True
    
    if "buy" in normalized:
        car_tokens = [
            "car",
            "cars",
            "suv",
            "sedan",
            "hatchback",
            "mpv",
            "vehicle",
            "ride",
        ]
        if any(token in normalized for token in car_tokens):
            return True
    
    return False


async def process_text_message(from_number: str, text: str, message_id: str):
    """
    Main orchestrator function that:
    1. Checks if user is in an active flow → Routes to flow handler
    2. Extracts intent from new messages → Routes to appropriate flow
    3. Generates generic response for car-related queries
    4. Sends response via send_whatsapp_message()
    
    Flow: process_text_message() → Check state → Extract intent → Route → Generate response → Send
    
    See MESSAGE_FLOW_DOCUMENTATION.md for complete flow details.
    
    Args:
        from_number: User's WhatsApp phone number
        text: Message text content
        message_id: WhatsApp message ID
    """
    # Input validation
    if not from_number or not isinstance(from_number, str):
        print(f"❌ [process_text_message] Invalid from_number: {from_number}")
        return
    
    if not text or not isinstance(text, str):
        print(f"❌ [process_text_message] Invalid text: {text}")
        return
    
    if not message_id or not isinstance(message_id, str):
        print(f"⚠️ [process_text_message] Invalid or missing message_id: {message_id}")
        # Continue processing as message_id is not critical
    
    # Validate phone number format (basic check)
    if not from_number.replace("+", "").replace(" ", "").isdigit():
        print(f"⚠️ [process_text_message] Phone number format may be invalid: {from_number}")
    
    # Validate text length (WhatsApp limit is 4096 characters)
    if len(text) > 4096:
        print(f"⚠️ [process_text_message] Text exceeds 4096 characters, truncating")
        text = text[:4096]
    
    print(f"🔵 [process_text_message] Processing message from {from_number}: '{text}'")
    
    try:
        # Step 1: Extract intent FIRST to detect flow switches
        intent_result: IntentResult = await extract_intent(text)
        print("🔵 [process_text_message] Intent extraction result:")
        print(f"  Intent: {intent_result.intent}")
        print(f"  Summary: {intent_result.summary}")
        print(f"  Confidence: {intent_result.confidence:.2f}")
        if intent_result.entities:
            print(f"  Entities: {intent_result.entities}")
        
        # Step 2: Check if user is in an active conversation flow
        state = conversation_manager.get_state(from_number)
        print(f"🔵 [process_text_message] Current state: {state.flow_name if state else 'None'}")
        
        # Step 3: Check if user wants to switch flows based on AI-detected intent
        # Rely entirely on AI intent extraction - no keyword matching
        detected_intent = intent_result.intent.lower() if intent_result.intent else ""
        confidence = intent_result.confidence
        
        # Determine flow based on AI-detected intent
        # Use higher confidence threshold when user is already in an active flow to prevent unwanted switches
        # This ensures continuation messages (e.g., "Honda" when asked for brand) don't trigger flow switches
        base_confidence_threshold = 0.5
        active_flow_threshold = 0.75  # Higher threshold when already in a flow
        
        confidence_threshold = active_flow_threshold if (state and state.flow_name) else base_confidence_threshold
        
        is_browse_intent = detected_intent == "browse_car" and confidence >= confidence_threshold
        is_valuation_intent = detected_intent == "car_valuation" and confidence >= confidence_threshold
        is_emi_intent = detected_intent == "emi" and confidence >= confidence_threshold
        is_about_us_intent = detected_intent == "about_us" and confidence >= confidence_threshold
        
        if state and state.flow_name and confidence_threshold == active_flow_threshold:
            print(f"🔵 [process_text_message] Using higher confidence threshold ({active_flow_threshold}) for flow switching since user is in active flow: {state.flow_name}")
        
        # Allow certain flows to handle related intents internally without forcing a switch
        # This prevents continuation messages (e.g., "Honda" when asked for brand) from triggering flow switches
        skip_auto_switch = False
        if state and state.flow_name == "browse_car":
            # Browse car flow can handle EMI intents internally
            if is_emi_intent:
                skip_auto_switch = True
                print(f"🔵 [process_text_message] Skipping flow switch - browse_car flow can handle EMI intent internally")
        elif (
            state
            and state.flow_name == "car_valuation"
            and is_browse_intent
            and (state.step or "") == "collecting_info"
        ):
            # While collecting valuation info, user messages often mention brands/models
            # that the global intent detector may misclassify as browse requests.
            # Only skip auto-switch if the latest message does NOT look like an explicit browse request.
            if _looks_like_explicit_browse_request(text):
                print("🔄 [process_text_message] Explicit browse request detected while in valuation flow – allowing switch.")
            else:
                skip_auto_switch = True
                print(f"🔵 [process_text_message] Skipping flow switch - user is providing car details in valuation flow")
        elif (
            state
            and state.flow_name == "car_valuation"
            and (state.step or "") in ["collecting_info", "confirming_details"]
        ):
            # When collecting or confirming details, user responses are likely continuations, not flow switches
            # Only allow switch if confidence is very high (>= 0.8) and intent is clearly different
            if confidence < 0.8:
                skip_auto_switch = True
                print(f"🔵 [process_text_message] Skipping flow switch - low confidence ({confidence:.2f}) during info collection")
        elif (
            state
            and state.flow_name == "emi"
            and (state.step or "") in ["selecting_car", "down_payment", "tenure"]
        ):
            # When in EMI flow collecting info, prevent switches unless very confident
            if confidence < 0.8:
                skip_auto_switch = True
                print(f"🔵 [process_text_message] Skipping flow switch - low confidence ({confidence:.2f}) during EMI info collection")
        
        # If user wants to switch flows, clear current state and route to new flow
        if state and state.flow_name and not skip_auto_switch:
            should_switch = False
            target_flow = None
            
            if is_browse_intent and state.flow_name != "browse_car":
                should_switch = True
                target_flow = "browse_car"
            elif is_valuation_intent and state.flow_name != "car_valuation":
                should_switch = True
                target_flow = "car_valuation"
            elif is_emi_intent and state.flow_name != "emi":
                should_switch = True
                target_flow = "emi"
            elif is_about_us_intent and state.flow_name != "about_us":
                should_switch = True
                target_flow = "about_us"
            
            if should_switch:
                print(f"🔄 [process_text_message] Flow switch detected: {state.flow_name} → {target_flow}")
                print(f"🧹 [process_text_message] Clearing old state and memory for {from_number}")
                
                # Clear state completely - this removes all data, flow_name, step, etc.
                conversation_manager.clear_state(from_number)
                
                # Verify state is actually cleared
                verify_state = conversation_manager.get_state(from_number)
                if verify_state is not None:
                    print(f"⚠️ [process_text_message] WARNING: State still exists after clear_state! Force clearing...")
                    conversation_manager.clear_state(from_number)  # Force clear again
                
                # Set local state to None to prevent reuse
                state = None
                
                # Route to the new flow with fresh state
                try:
                    print(f"🔄 [process_text_message] Initializing new {target_flow} flow for {from_number}")
                    if target_flow == "browse_car":
                        response_text = await handle_browse_car_flow(from_number, text, intent_result)
                    elif target_flow == "car_valuation":
                        from car_valuation_flow import handle_car_valuation_flow
                        response_text = await handle_car_valuation_flow(from_number, text, intent_result)
                    elif target_flow == "emi":
                        from emi_flow import handle_emi_flow
                        response_text = await handle_emi_flow(from_number, text, intent_result)
                    elif target_flow == "about_us":
                        from about_us_flow import handle_about_us_flow
                        response_text = await handle_about_us_flow(from_number, text, intent_result)
                    else:
                        raise ValueError(f"Unknown target flow: {target_flow}")
                    
                    # Verify new state was created correctly
                    new_state = conversation_manager.get_state(from_number)
                    if new_state:
                        print(f"✅ [process_text_message] New state created: flow={new_state.flow_name}, step={new_state.step}, data_keys={list(new_state.data.keys())}")
                    else:
                        print(f"⚠️ [process_text_message] WARNING: No state created after flow switch!")
                    
                    result = await send_whatsapp_message(from_number, response_text)
                    if result is None:
                        print(f"⚠️ [process_text_message] WARNING: Failed to send {target_flow} flow response to {from_number}")
                    else:
                        print(f"✅ [process_text_message] Successfully switched to {target_flow} flow for {from_number}")
                    return
                except Exception as switch_exc:
                    print(f"❌ [process_text_message] Error switching to {target_flow} flow: {switch_exc}")
                    import traceback
                    traceback.print_exc()
                    # Clear state again in case of error to prevent stale state
                    conversation_manager.clear_state(from_number)
                    # Fall through to normal processing
        
        # PRIORITY: If user is in an active flow, route to that flow first (preserve continuity)
        # This matches the behavior of intent_route.py and ensures context is maintained
        # Only switch flows if intent is very clear and confident (handled above)
        if state and state.flow_name:
            # Check if there's a pending flow switch that needs confirmation
            if state.pending_flow_switch:
                # User is responding to a confirmation prompt - let the current flow handle it
                print(f"🔵 [process_text_message] Pending flow switch detected: {state.pending_flow_switch.get('target_flow')}")
            
            # Route to the active flow - this preserves conversation context
            # The flow handler will interpret the message in the correct context
            if state.flow_name == "browse_car":
                # User is in browse car flow, handle it directly
                # Pass intent_result so flow handler can use it for better context understanding
                try:
                    response_text = await handle_browse_car_flow(from_number, text, intent_result)
                    result = await send_whatsapp_message(from_number, response_text)
                    if result is None:
                        print(f"⚠️ [process_text_message] WARNING: Failed to send browse car flow response to {from_number}")
                    else:
                        print(f"Browse car flow response sent to {from_number}")
                    return
                except Exception as flow_exc:
                    print(f"❌ [process_text_message] Error in browse car flow: {flow_exc}")
                    import traceback
                    traceback.print_exc()
                    # Fall through to normal processing
            elif state.flow_name == "car_valuation":
                # User is in car valuation flow, handle it directly
                # Pass intent_result so flow handler can use it for better context understanding
                try:
                    from car_valuation_flow import handle_car_valuation_flow
                    response_text = await handle_car_valuation_flow(from_number, text, intent_result)
                    result = await send_whatsapp_message(from_number, response_text)
                    if result is None:
                        print(f"⚠️ [process_text_message] WARNING: Failed to send car valuation flow response to {from_number}")
                    else:
                        print(f"Car valuation flow response sent to {from_number}")
                    return
                except Exception as flow_exc:
                    print(f"❌ [process_text_message] Error in car valuation flow: {flow_exc}")
                    import traceback
                    traceback.print_exc()
                    # Fall through to normal processing
            elif state.flow_name == "emi":
                # User is in EMI flow, handle it directly
                # Pass intent_result so flow handler can use it for better context understanding
                try:
                    from emi_flow import handle_emi_flow
                    response_text = await handle_emi_flow(from_number, text, intent_result)
                    result = await send_whatsapp_message(from_number, response_text)
                    if result is None:
                        print(f"⚠️ [process_text_message] WARNING: Failed to send EMI flow response to {from_number}")
                    else:
                        print(f"EMI flow response sent to {from_number}")
                    return
                except Exception as flow_exc:
                    print(f"❌ [process_text_message] Error in EMI flow: {flow_exc}")
                    import traceback
                    traceback.print_exc()
                    # Fall through to normal processing
            elif state.flow_name == "about_us":
                # User is in about_us flow, handle it directly
                try:
                    from about_us_flow import handle_about_us_flow
                    response_text = await handle_about_us_flow(from_number, text, intent_result)
                    result = await send_whatsapp_message(from_number, response_text)
                    if result is None:
                        print(f"⚠️ [process_text_message] WARNING: Failed to send about_us flow response to {from_number}")
                    else:
                        print(f"About us flow response sent to {from_number}")
                    return
                except Exception as flow_exc:
                    print(f"❌ [process_text_message] Error in about_us flow: {flow_exc}")
                    import traceback
                    traceback.print_exc()
                    # Fall through to normal processing
        
        
        # Step 4: Route to appropriate flow based on AI-detected intent (if not already in a flow)
        # Use AI intent detection exclusively - no keyword matching
        # Only route to flows if confidence is reasonable (>= 0.5)
        if not state or not state.flow_name:
            if is_browse_intent:
                # Route to browse car flow
                try:
                    response_text = await handle_browse_car_flow(from_number, text, intent_result)
                    result = await send_whatsapp_message(from_number, response_text)
                    if result is None:
                        print(f"⚠️ [process_text_message] WARNING: Failed to send browse car flow response to {from_number}")
                    else:
                        print(f"✅ [process_text_message] Browse car flow initiated for {from_number}")
                    return
                except Exception as flow_exc:
                    print(f"❌ [process_text_message] Error initiating browse car flow: {flow_exc}")
                    import traceback
                    traceback.print_exc()
                    # Fall through to normal processing
            
            elif is_valuation_intent:
                # Route to car valuation flow
                try:
                    from car_valuation_flow import handle_car_valuation_flow
                    response_text = await handle_car_valuation_flow(from_number, text, intent_result)
                    result = await send_whatsapp_message(from_number, response_text)
                    if result is None:
                        print(f"⚠️ [process_text_message] WARNING: Failed to send car valuation flow response to {from_number}")
                    else:
                        print(f"✅ [process_text_message] Car valuation flow initiated for {from_number}")
                    return
                except Exception as flow_exc:
                    print(f"❌ [process_text_message] Error initiating car valuation flow: {flow_exc}")
                    import traceback
                    traceback.print_exc()
                    # Fall through to normal processing
            
            elif is_emi_intent:
                # Route to EMI flow
                try:
                    from emi_flow import handle_emi_flow
                    response_text = await handle_emi_flow(from_number, text, intent_result)
                    result = await send_whatsapp_message(from_number, response_text)
                    if result is None:
                        print(f"⚠️ [process_text_message] WARNING: Failed to send EMI flow response to {from_number}")
                    else:
                        print(f"✅ [process_text_message] EMI flow initiated for {from_number}")
                    return
                except Exception as flow_exc:
                    print(f"❌ [process_text_message] Error initiating EMI flow: {flow_exc}")
                    import traceback
                    traceback.print_exc()
                    # Fall through to normal processing
            
            elif is_about_us_intent:
                # Route to about_us flow
                try:
                    from about_us_flow import handle_about_us_flow
                    response_text = await handle_about_us_flow(from_number, text, intent_result)
                    result = await send_whatsapp_message(from_number, response_text)
                    if result is None:
                        print(f"⚠️ [process_text_message] WARNING: Failed to send about_us flow response to {from_number}")
                    else:
                        print(f"✅ [process_text_message] About us flow initiated for {from_number}")
                    return
                except Exception as flow_exc:
                    print(f"❌ [process_text_message] Error initiating about_us flow: {flow_exc}")
                    import traceback
                    traceback.print_exc()
                    # Fall through to normal processing
        
        # Step 6: Determine if the query is car-related
        car_related = is_car_related(intent_result, text)
        print(f"  Car-related: {car_related}")
        
        # Step 7: Generate human-like response based on intent
        try:
            response_text = await generate_response(
                original_message=text,
                intent_result=intent_result,
                is_car_related=car_related
            )
            print(f"Generated response: {response_text}")
            
            # Step 8: Send the response back to the user
            print(f"🔵 [process_text_message] About to send response: {response_text[:100]}...")
            result = await send_whatsapp_message(from_number, response_text)
            if result is None:
                print(f"⚠️ [process_text_message] WARNING: Failed to send response to {from_number} - send_whatsapp_message returned None")
            else:
                print(f"✅ [process_text_message] Response sent to {from_number}")
            
        except ResponseGenerationError as exc:
            print(f"❌ [process_text_message] Response generation failed: {exc}")
            import traceback
            traceback.print_exc()
            # Fallback response for out-of-context questions
            if not car_related:
                fallback = (
                    "I appreciate your question! I'm specifically here to help "
                    "with car-related queries like maintenance, repairs, insurance, "
                    "or vehicle information. How can I assist you with your car today?"
                )
            else:
                fallback = (
                    "I'm having trouble processing that right now. Could you "
                    "please rephrase your car-related question? I'm here to help!"
                )
            try:
                print(f"🔵 [process_text_message] Attempting to send ResponseGenerationError fallback...")
                result = await send_whatsapp_message(from_number, fallback)
                print(f"✅ [process_text_message] Fallback response sent to {from_number}, result: {result}")
            except Exception as send_exc:
                print(f"❌ [process_text_message] CRITICAL: Failed to send fallback response: {send_exc}")
                import traceback
                traceback.print_exc()
                print(f"🚨🚨🚨 CRITICAL: Cannot send messages to user {from_number} 🚨🚨🚨")
            
    except IntentExtractionError as exc:
        print(f"❌ [process_text_message] Intent extraction failed: {exc}")
        import traceback
        traceback.print_exc()
        # Fallback for intent extraction failures
        fallback = (
            "I'm having some technical difficulties understanding your message. "
            "Could you please rephrase your question about cars? I'm here to help!"
        )
        try:
            print(f"🔵 [process_text_message] Attempting to send IntentExtractionError fallback...")
            result = await send_whatsapp_message(from_number, fallback)
            print(f"✅ [process_text_message] IntentExtractionError fallback sent, result: {result}")
        except Exception as send_exc:
            print(f"❌ [process_text_message] CRITICAL: Failed to send IntentExtractionError fallback: {send_exc}")
            import traceback
            traceback.print_exc()
        
    except ValueError as exc:
        print(f"❌ [process_text_message] Invalid message for intent extraction: {exc}")
        import traceback
        traceback.print_exc()
        # Handle empty or invalid messages
        fallback = (
            "I didn't quite catch that. Could you please send me a message "
            "about your car? I'm here to help with car-related questions!"
        )
        try:
            print(f"🔵 [process_text_message] Attempting to send ValueError fallback...")
            result = await send_whatsapp_message(from_number, fallback)
            print(f"✅ [process_text_message] ValueError fallback sent, result: {result}")
        except Exception as send_exc:
            print(f"❌ [process_text_message] CRITICAL: Failed to send ValueError fallback: {send_exc}")
            import traceback
            traceback.print_exc()
    
    except Exception as exc:
        print(f"❌ [process_text_message] Unexpected error processing message: {exc}")
        import traceback
        traceback.print_exc()
        # Generic fallback for any other errors
        fallback = (
            "I encountered an issue processing your message. Please try again "
            "with a car-related question, and I'll do my best to help!"
        )
        try:
            print(f"🔵 [process_text_message] Attempting to send generic Exception fallback...")
            result = await send_whatsapp_message(from_number, fallback)
            print(f"✅ [process_text_message] Generic Exception fallback sent, result: {result}")
        except Exception as send_exc:
            print(f"❌ [process_text_message] CRITICAL: Failed to send generic Exception fallback: {send_exc}")
            import traceback
            traceback.print_exc()
            print(f"🚨🚨🚨 CRITICAL: Cannot send ANY messages to user {from_number} 🚨🚨🚨")


async def process_image_message(from_number: str, image_id: str, caption: str, message_id: str):
    """
    Process incoming image messages
    Add your business logic here
    """
    pass


# Optional: Helper function to send WhatsApp messages via Meta API
async def send_whatsapp_message(
    to: str,
    message: str,
    phone_number_id: Optional[str] = None,
    access_token: Optional[str] = None
):
    """
    Send a WhatsApp message using Meta's Graph API.
    
    This is the final step in the output flow. All flow handlers return strings
    that are sent via this function.
    
    Flow: send_whatsapp_message() → Meta Graph API → WhatsApp User
    
    See MESSAGE_FLOW_DOCUMENTATION.md for complete flow details.
    
    Args:
        to: Recipient phone number (WhatsApp format: country code + number)
        message: Message text to send
        phone_number_id: Optional phone number ID (defaults to env var)
        access_token: Optional access token (defaults to env var)
    
    Returns:
        API response JSON from Meta
    
    Raises:
        ValueError: If PHONE_NUMBER_ID or ACCESS_TOKEN are missing, or if inputs are invalid
        httpx.HTTPStatusError: If API returns non-200 status
        httpx.RequestError: If network request fails
    """
    import httpx
    
    # Input validation
    if not to or not isinstance(to, str):
        error_msg = f"❌ ERROR: Invalid 'to' parameter: {to}"
        print(error_msg)
        raise ValueError(error_msg)
    
    if not message or not isinstance(message, str):
        error_msg = f"❌ ERROR: Invalid 'message' parameter: {message}"
        print(error_msg)
        raise ValueError(error_msg)
    
    # Validate phone number format (basic check - should be digits with optional +)
    to_clean = to.replace("+", "").replace(" ", "").replace("-", "")
    if not to_clean.isdigit():
        print(f"⚠️ [send_whatsapp_message] Phone number format may be invalid: {to}")
    
    # Validate message length (WhatsApp limit is 4096 characters)
    if len(message) > 4096:
        print(f"⚠️ [send_whatsapp_message] Message exceeds 4096 characters, truncating")
        message = message[:4096]
    
    if len(message) == 0:
        error_msg = "❌ ERROR: Message is empty"
        print(error_msg)
        raise ValueError(error_msg)
    
    phone_number_id = phone_number_id or os.getenv("PHONE_NUMBER_ID")
    access_token = access_token or os.getenv("ACCESS_TOKEN")
    
    print(f"📤 [send_whatsapp_message] ========== STARTING MESSAGE SEND ==========")
    print(f"📤 [send_whatsapp_message] To: {to}")
    print(f"📤 [send_whatsapp_message] Message length: {len(message)} characters")
    print(f"📤 [send_whatsapp_message] Message preview: {message[:100]}...")
    
    if not phone_number_id:
        error_msg = "❌ ERROR: PHONE_NUMBER_ID environment variable is missing!"
        print(error_msg)
        print(f"📤 [send_whatsapp_message] Available env vars: PHONE_NUMBER_ID={bool(phone_number_id)}, ACCESS_TOKEN={bool(access_token)}")
        raise ValueError(error_msg)
    
    if not access_token:
        error_msg = "❌ ERROR: ACCESS_TOKEN environment variable is missing!"
        print(error_msg)
        print(f"📤 [send_whatsapp_message] Available env vars: PHONE_NUMBER_ID={bool(phone_number_id)}, ACCESS_TOKEN={bool(access_token)}")
        raise ValueError(error_msg)
    
    print(f"📤 [send_whatsapp_message] ✅ Credentials validated")
    print(f"📤 [send_whatsapp_message] Using Phone Number ID: {phone_number_id[:10]}...")
    print(f"📤 [send_whatsapp_message] Access Token present: {bool(access_token)}")
    
    url = f"https://graph.facebook.com/v18.0/{phone_number_id}/messages"
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {
            "body": message
        }
    }
    
    print(f"📤 [send_whatsapp_message] URL: {url}")
    print(f"📤 [send_whatsapp_message] Payload: {payload}")
    
    # Retry configuration
    max_retries = 3
    retry_delay = 1.0  # Start with 1 second delay
    response = None
    
    try:
        for attempt in range(max_retries):
            try:
                # Increase timeout to 60 seconds for WhatsApp API
                timeout = httpx.Timeout(60.0, connect=10.0)
                async with httpx.AsyncClient(timeout=timeout) as client:
                    response = await client.post(url, json=payload, headers=headers)
                    break  # Success, exit retry loop
            except (httpx.ReadTimeout, httpx.ConnectTimeout, httpx.PoolTimeout) as timeout_error:
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)  # Exponential backoff
                    print(f"⚠️ [send_whatsapp_message] Timeout on attempt {attempt + 1}/{max_retries}, retrying in {wait_time:.1f}s...")
                    import asyncio
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    # Last attempt failed, raise the error
                    raise timeout_error
        
        if response is None:
            raise httpx.RequestError("Failed to get response after all retries")
        
        print(f"📤 [send_whatsapp_message] Response status: {response.status_code}")
        print(f"📤 [send_whatsapp_message] Response headers: {dict(response.headers)}")
        
        # Try to get response body
        try:
            response_json = response.json()
            print(f"📤 [send_whatsapp_message] Response body: {response_json}")
        except:
            response_text = response.text
            print(f"📤 [send_whatsapp_message] Response text: {response_text}")
        
        # Check for errors in response
        if response.status_code != 200:
            error_msg = f"❌ ERROR: WhatsApp API returned status {response.status_code}"
            print(error_msg)
            try:
                error_detail = response.json()
                print(f"❌ ERROR DETAILS: {error_detail}")
            except:
                print(f"❌ ERROR DETAILS: {response.text}")
            # Don't raise - let the exception handler below catch it
            # This ensures webhook always returns 200 to Meta
            raise httpx.HTTPStatusError(
                f"API returned {response.status_code}",
                request=response.request,
                response=response
            )
        
        # Only raise if status is not 200 (already handled above)
        if response.status_code != 200:
            response.raise_for_status()
        print(f"✅ [send_whatsapp_message] Message sent successfully to {to}")
        return response.json()
            
    except httpx.HTTPStatusError as e:
        error_msg = f"❌ HTTP Error sending message: {e}"
        print(error_msg)
        if hasattr(e, 'response') and e.response:
            try:
                error_detail = e.response.json()
                print(f"❌ Error details: {error_detail}")
            except:
                print(f"❌ Error text: {e.response.text}")
        # Don't raise - log the error but don't crash the webhook handler
        # The webhook should always return 200 to Meta
        return None
    except (httpx.ReadTimeout, httpx.ConnectTimeout, httpx.PoolTimeout) as timeout_error:
        error_msg = f"❌ Timeout Error sending message after {max_retries} attempts: {timeout_error}"
        print(error_msg)
        print(f"⚠️ [send_whatsapp_message] This may be due to network issues or WhatsApp API being slow. The message may still be delivered.")
        # Don't raise - log the error but don't crash the webhook handler
        # WhatsApp API sometimes times out but the message still gets delivered
        return None
    except httpx.RequestError as e:
        error_msg = f"❌ Request Error sending message: {e}"
        print(error_msg)
        import traceback
        traceback.print_exc()
        # Don't raise - log the error but don't crash the webhook handler
        return None
    except Exception as e:
        error_msg = f"❌ Unexpected error sending message: {type(e).__name__}: {e}"
        print(error_msg)
        import traceback
        traceback.print_exc()
        # Don't raise - log the error but don't crash the webhook handler
        return None


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)

