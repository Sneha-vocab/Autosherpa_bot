from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Any, Dict
import uvicorn

from intent_service import extract_intent, generate_response, is_car_related
from conversation_state import conversation_manager, ConversationState
from browse_car_flow import handle_browse_car_flow
from car_valuation_flow import handle_car_valuation_flow
from emi_flow import handle_emi_flow
from about_us_flow import handle_about_us_flow

from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(
    title="Intent Extraction & Router API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors with detailed error messages."""
    return JSONResponse(
        status_code=422,
        content={
            "detail": exc.errors(),
            "body": str(exc.body) if hasattr(exc, 'body') else None
        }
    )


BASE_CONFIDENCE_THRESHOLD = 0.5
ACTIVE_FLOW_THRESHOLD = 0.75  # Higher threshold when already in a flow


# --- Request / Response Schemas ---
class IntentRequest(BaseModel):
    user_id: str
    message_text: str
    model: Optional[str] = None
    timeout: float = 12.0


class StateSnapshot(BaseModel):
    user_id: str
    flow_name: Optional[str] = None
    step: Optional[str] = None
    data: Optional[dict] = None
    pending_flow_switch: Optional[dict] = None


class IntentResponse(BaseModel):
    intent: str
    confidence: float
    metadata: Optional[dict] = None
    response_from_flow: Optional[str] = None
    state_before: Optional[StateSnapshot] = None
    state_after: Optional[StateSnapshot] = None


def _state_to_snapshot(state: Optional["ConversationState"]) -> Optional[StateSnapshot]:
    if not state:
        return None
    return StateSnapshot(
        user_id=state.user_id,
        flow_name=state.flow_name,
        step=state.step,
        data=state.data,
        pending_flow_switch=state.pending_flow_switch,
    )


def _choose_flow_from_intent(intent_name: str) -> Optional[str]:
    if not intent_name:
        return None
    ln = intent_name.lower()
    if "browse" in ln or "buy" in ln or "purchase" in ln or ln == "browse_car":
        return "browse_car"
    if "valuation" in ln or "value" in ln or ln == "car_valuation":
        return "car_valuation"
    if "emi" in ln or "loan" in ln or ln == "emi":
        return "emi"
    if "about" in ln or "about_us" in ln or "company" in ln:
        return "about_us"
    if "general" in ln or ln == "general":
        return "general"
    return None


@app.post("/route-message", response_model=IntentResponse)
async def route_message(req: IntentRequest):
    # Validate required fields
    if not req.user_id or not isinstance(req.user_id, str):
        raise HTTPException(status_code=400, detail="user_id is required and must be a string")
    if not req.message_text or not isinstance(req.message_text, str):
        raise HTTPException(status_code=400, detail="message_text is required and must be a string")

    user_id = req.user_id.strip()
    message = req.message_text.strip()
    
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id cannot be empty")
    if not message:
        raise HTTPException(status_code=400, detail="message_text cannot be empty")

    # Snapshot before processing
    state_before = conversation_manager.get_state(user_id)
    snapshot_before = _state_to_snapshot(state_before)

    # Extract intent
    try:
        intent_result = await extract_intent(message_text=message, model=req.model, timeout=req.timeout)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Intent extraction failed")

    intent_name = intent_result.intent if intent_result else "unknown"
    confidence = intent_result.confidence if intent_result else 0.0

    # Decide target flow
    active_flow = state_before.flow_name if state_before else None
    detected_flow = _choose_flow_from_intent(intent_name)

    target_flow = None
    if active_flow:
        target_flow = active_flow
        if (detected_flow and 
            detected_flow != active_flow and 
            detected_flow != "general" and  # Never switch to general from an active flow
            confidence >= ACTIVE_FLOW_THRESHOLD):
            target_flow = detected_flow
    else:
        if detected_flow:
            # For general intent, accept with any confidence (greetings, etc.)
            if detected_flow == "general":
                target_flow = detected_flow
            elif confidence >= BASE_CONFIDENCE_THRESHOLD:
                target_flow = detected_flow
            else:
                # Low confidence for specific flows
                raise HTTPException(status_code=404, detail="Could not determine flow from intent (low confidence)")
        else:
            # Unknown / low confidence
            raise HTTPException(status_code=404, detail="Could not determine flow from intent (low confidence)")

    # Route to chosen flow handler
    response_text: Optional[str] = None
    try:
        if target_flow == "browse_car":
            response_text = await handle_browse_car_flow(user_id=user_id, message=message, intent_result=intent_result)
        elif target_flow == "car_valuation":
            response_text = await handle_car_valuation_flow(user_id=user_id, message=message, intent_result=intent_result)
        elif target_flow == "emi":
            response_text = await handle_emi_flow(user_id=user_id, message=message, intent_result=intent_result)
        elif target_flow == "about_us":
            response_text = await handle_about_us_flow(user_id=user_id, message=message, intent_result=intent_result)
        elif target_flow == "general":
            # Use the existing generate_response function for general queries
            car_related = is_car_related(intent_result, message)
            response_text = await generate_response(
                original_message=message,
                intent_result=intent_result,
                is_car_related=car_related
            )
        else:
            # Fallback: return an informative message
            response_text = "Sorry, I can't handle that request right now."
    except Exception as exc:
        # Keep this concise but useful for debugging
        raise HTTPException(status_code=500, detail=f"Flow handler error: {str(exc)}")

    state_after = conversation_manager.get_state(user_id)
    snapshot_after = _state_to_snapshot(state_after)

    return IntentResponse(
        intent=intent_name,
        confidence=confidence,
        metadata=getattr(intent_result, "entities", None) or getattr(intent_result, "metadata", None),
        response_from_flow=response_text,
        state_before=snapshot_before,
        state_after=snapshot_after,
    )


if __name__ == "__main__":
    uvicorn.run(app, port=8003)