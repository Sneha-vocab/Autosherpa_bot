"""Service Booking Flow Handler."""

import re
from typing import Optional, List, Dict, Any
from datetime import datetime
from conversation_state import conversation_manager, ConversationState
from database import car_db
from intent_service import generate_response
from service_booking_analyzer import (
    process_service_booking_message,
    ServiceBookingAnalysisError,
    AVAILABLE_SERVICES,
    SERVICE_TYPES,
)

# Cache for brands (fetched from database)
_brands_cache: Optional[List[str]] = None


async def get_brands_from_db() -> List[str]:
    """Get available brands from database."""
    global _brands_cache
    if _brands_cache is None and car_db:
        try:
            _brands_cache = await car_db.get_available_brands()
        except Exception as e:
            print(f"Error fetching brands from database: {e}")
            _brands_cache = []
    return _brands_cache or []


def clear_brands_cache():
    """Clear brands cache to force refresh from database."""
    global _brands_cache
    _brands_cache = None


def extract_year_from_message(message: str) -> Optional[int]:
    """Extract year from message. Returns 4-digit year."""
    # Look for 4-digit years (1990-2030)
    patterns = [
        r'\b(19[9]\d|20[0-3]\d)\b',  # 1990-2039
        r'year\s*[:\-]?\s*(\d{4})',
        r'(\d{4})\s*year',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, message)
        if match:
            year = int(match.group(1))
            current_year = datetime.now().year
            if 1990 <= year <= current_year:
                return year
    
    return None


def extract_registration_number(message: str) -> Optional[str]:
    """Extract registration number from message."""
    # Pattern for Indian registration numbers: XX##XX####
    pattern = r'\b([A-Z]{2}\d{2}[A-Z]{1,2}\d{4})\b'
    match = re.search(pattern, message.upper())
    if match:
        return match.group(1)
    return None


async def extract_brand_from_message(message: str) -> Optional[str]:
    """Extract car brand from user message by checking against database brands."""
    message_lower = message.lower()
    brands = await get_brands_from_db()
    
    # Check for exact or partial matches
    for brand in brands:
        brand_lower = brand.lower()
        if brand_lower in message_lower or message_lower in brand_lower:
            return brand
    
    return None


def format_services_list() -> str:
    """Format list of available services for display."""
    message = (
        "🚗 *At Sherpa Hyundai, we offer everything you need — from car buying to servicing — all under one roof!*\n\n"
        "*OUR SERVICES INCLUDE:*\n\n"
        "*1. New Car Sales*\n"
        "   • Full range of Hyundai models\n"
        "   • Expert sales consultation\n"
        "   • Test drive at your convenience\n\n"
        "*2. Certified Pre-Owned Cars*\n"
        "   • Thoroughly inspected & certified\n"
        "   • Transparent pricing & service history\n"
        "   • Finance & exchange options\n\n"
        "*3. Vehicle Servicing & Repairs*\n"
        "   • Hyundai-certified technicians\n"
        "   • Genuine spare parts\n"
        "   • Quick turnaround & pickup-drop facility\n\n"
        "*4. Bodyshop & Insurance Claims*\n"
        "   • Accident repairs & dent-paint services\n"
        "   • Hassle-free insurance claim assistance\n"
        "   • Cashless facility with major insurers\n\n"
        "*5. Finance & Loan Assistance*\n"
        "   • Tie-ups with top banks & NBFCs\n"
        "   • Best interest rates & fast approvals\n"
        "   • On-road pricing breakdown\n\n"
        "*6. Car Insurance & Renewals*\n"
        "   • Instant insurance quotes\n"
        "   • Renewal reminders\n"
        "   • Claim support from start to finish\n\n"
        "*7. RC Transfer & Documentation*\n"
        "   • Ownership transfer assistance\n"
        "   • RTO support\n"
        "   • Documentation help for resale or exchange\n\n"
        "Want to explore a service in detail?\n\n"
        "1️⃣ Book a Service (We will call you back shortly)\n"
        "2️⃣ Browse Used Cars\n"
        "3️⃣ Talk to Our Team\n"
        "4️⃣ Back to main menu\n\n"
        "Please select an option (1, 2, 3, or 4):"
    )
    return message


def format_service_booking_confirmation(booking_data: Dict[str, Any]) -> str:
    """Format service booking confirmation message."""
    service = booking_data.get("service", "N/A")
    make = booking_data.get("make", "N/A")
    car_model = booking_data.get("model", "N/A")
    year = booking_data.get("year", "N/A")
    registration = booking_data.get("registration_number", "N/A")
    service_type = booking_data.get("service_type", "N/A")
    booking_id = booking_data.get("booking_id", "N/A")
    customer_name = booking_data.get("customer_name", "N/A")
    phone = booking_data.get("phone_number", "N/A")
    
    message = (
        f"✅ *Service Booking Confirmed!*\n\n"
        f"*Booking ID:* #{booking_id}\n\n"
        f"*Service Details:*\n"
        f"• Service: {service}\n"
        f"• Service Type: {service_type}\n\n"
        f"*Vehicle Details:*\n"
        f"• Make: {make}\n"
        f"• Model: {car_model}\n"
        f"• Year: {year}\n"
        f"• Registration: {registration}\n\n"
        f"*Customer Details:*\n"
        f"• Name: {customer_name}\n"
        f"• Phone: {phone}\n\n"
        f"Our team will call you back shortly to confirm the details and schedule your service! 📞\n\n"
        f"Is there anything else I can help you with?"
    )
    
    return message


async def handle_service_booking_flow(
    user_id: str,
    message: str,
    intent_result: Any
) -> str:
    """Handle the service booking flow using AI-driven system prompts."""
    state = conversation_manager.get_state(user_id)
    
    # Check for exit/back to main menu (check early, but allow option 4 in showing_services step)
    message_lower = message.lower().strip()
    if state and state.step != "showing_services":
        exit_keywords = ["back", "menu", "main menu", "exit", "cancel", "quit", "stop", "done"]
        exit_pattern = r'\b(?:' + '|'.join(re.escape(kw) for kw in exit_keywords) + r')\b'
        if re.search(exit_pattern, message_lower):
            conversation_manager.clear_state(user_id)
            return (
                "Sure! How can I help you today? 😊\n\n"
                "You can:\n"
                "• Browse used cars\n"
                "• Get car valuation\n"
                "• Calculate EMI\n"
                "• Book a service\n\n"
                "What would you like to do?"
            )
    
    # Get available brands from database
    available_brands = await get_brands_from_db()
    
    # Initialize flow if not already started
    # If switching from another flow, clear old state first
    if state is None or state.flow_name != "service_booking":
        if state is not None and state.flow_name != "service_booking":
            print(f"🔄 [service_booking_flow] Switching from {state.flow_name} to service_booking - clearing old state")
            conversation_manager.clear_state(user_id)
        # Create fresh state for service_booking flow
        conversation_manager.set_state(
            user_id,
            ConversationState(
                user_id=user_id,
                flow_name="service_booking",
                step="showing_services",
                data={}  # Ensure fresh empty data dictionary
            )
        )
        print(f"🔵 [service_booking_flow] State after init: flow=service_booking, step=showing_services, data_keys=[]")
        return format_services_list()
    
    # Use AI to process the message and make decisions
    try:
        ai_result = await process_service_booking_message(
            message=message,
            conversation_context={
                "step": state.step,
                "data": state.data
            },
            available_brands=available_brands,
        )
        
        action = ai_result.get("action")
        extracted_data = ai_result.get("extracted_data", {})
        next_step = ai_result.get("next_step")
        update_state = ai_result.get("update_state", {})
        ai_response = ai_result.get("response", "")
        
        print(f"🤖 [service_booking_flow] AI Decision - Action: {action}, Next Step: {next_step}")
        
        # Handle special actions in showing_services step
        if state.step == "showing_services":
            if message_lower in ["2", "browse", "browse cars", "used cars"]:
                # Check if we're waiting for confirmation
                pending_switch = state.pending_flow_switch
                if pending_switch and pending_switch.get("target_flow") == "browse_car":
                    # User is responding to confirmation
                    if any(word in message_lower for word in ["yes", "yep", "yeah", "sure", "ok", "okay", "confirm", "proceed", "2", "browse", "browse cars", "used cars"]):
                        # User confirmed - proceed with switch
                        conversation_manager.clear_state(user_id)
                        from browse_car_flow import handle_browse_car_flow
                        return await handle_browse_car_flow(user_id, "I want to browse cars", None)
                    elif any(word in message_lower for word in ["no", "nope", "cancel", "back", "stay"]):
                        # User declined - clear pending switch and continue
                        conversation_manager.update_state(user_id, pending_flow_switch=None)
                        return format_services_list()
                    else:
                        # Unclear response - ask again
                        return pending_switch.get("confirmation_message", "Would you like to browse cars? (Yes/No)")
                
                # Check if AI detected ambiguity
                needs_confirmation = ai_result.get("needs_confirmation", False)
                if needs_confirmation:
                    confirmation_msg = ai_result.get("confirmation_message") or (
                        "I see you mentioned browsing cars. Would you like to switch to browsing cars now?\n\n"
                        "Please reply with 'Yes' to browse cars, or 'No' to continue with service booking."
                    )
                    conversation_manager.update_state(
                        user_id,
                        pending_flow_switch={
                            "target_flow": "browse_car",
                            "target_message": message,
                            "confirmation_message": confirmation_msg
                        }
                    )
                    return confirmation_msg
                
                # No confirmation needed - proceed with switch
                conversation_manager.clear_state(user_id)
                from browse_car_flow import handle_browse_car_flow
                return await handle_browse_car_flow(user_id, "I want to browse cars", None)
            elif message_lower in ["3", "talk", "team", "contact"]:
                return (
                    "Great! Our team is here to help! 👥\n\n"
                    "You can reach us at:\n"
                    "📞 Phone: [Contact Number]\n"
                    "📧 Email: [Email Address]\n"
                    "📍 Address: [Showroom Address]\n\n"
                    "Or you can book a service and we'll call you back shortly!"
                )
            elif message_lower in ["4", "back", "menu", "main menu"]:
                conversation_manager.clear_state(user_id)
                return (
                    "Sure! How can I help you today? 😊\n\n"
                    "You can:\n"
                    "• Browse used cars\n"
                    "• Get car valuation\n"
                    "• Calculate EMI\n"
                    "• Book a service\n\n"
                    "What would you like to do?"
                )
        
        # Execute action based on AI's decision
        if action == "select_service" or (state.step == "showing_services" and message_lower in ["1", "book", "book service"]):
            # AI determined user selected a service
            service_name = update_state.get("service") or extracted_data.get("service_name") or "Vehicle Servicing & Repairs"
            conversation_manager.update_data(user_id, service=service_name)
            conversation_manager.update_state(user_id, step="collecting_vehicle_details")
            return ai_response if ai_response else (
                "Perfect! Let's book a service for you! 🚗🔧\n\n"
                "Please provide your vehicle details:\n"
                "• Make/Brand\n"
                "• Model\n"
                "• Year\n"
                "• Registration Number\n\n"
                "Let's start with the car make/brand:"
            )
        
        elif action == "browse_cars":
            # AI determined user wants to browse cars - check if confirmation needed
            needs_confirmation = ai_result.get("needs_confirmation", False)
            pending_switch = state.pending_flow_switch
            
            # Check if we're waiting for confirmation
            if pending_switch and pending_switch.get("target_flow") == "browse_car":
                # User is responding to confirmation
                message_lower = message.lower().strip()
                if any(word in message_lower for word in ["yes", "yep", "yeah", "sure", "ok", "okay", "confirm", "proceed"]):
                    # User confirmed - proceed with switch
                    conversation_manager.clear_state(user_id)
                    from browse_car_flow import handle_browse_car_flow
                    return await handle_browse_car_flow(user_id, "I want to browse cars", None)
                elif any(word in message_lower for word in ["no", "nope", "cancel", "back", "stay"]):
                    # User declined - clear pending switch and continue in current flow
                    conversation_manager.update_state(user_id, pending_flow_switch=None)
                    return format_services_list()
                else:
                    # Unclear response - ask again
                    return pending_switch.get("confirmation_message", "Would you like to browse cars? (Yes/No)")
            
            # Check if confirmation is needed
            if needs_confirmation:
                # Store pending switch and ask for confirmation
                confirmation_msg = ai_result.get("confirmation_message") or (
                    "I see you mentioned browsing cars. Would you like to switch to browsing cars now?\n\n"
                    "Please reply with 'Yes' to browse cars, or 'No' to continue with service booking."
                )
                conversation_manager.update_state(
                    user_id,
                    pending_flow_switch={
                        "target_flow": "browse_car",
                        "target_message": message,
                        "confirmation_message": confirmation_msg
                    }
                )
                return confirmation_msg
            
            # No confirmation needed - proceed with switch
            conversation_manager.clear_state(user_id)
            from browse_car_flow import handle_browse_car_flow
            return await handle_browse_car_flow(user_id, "I want to browse cars", None)
        
        elif action == "collect_service_type":
            # AI determined vehicle details collected, collect service type
            if update_state:
                conversation_manager.update_data(user_id, **update_state)
            
            conversation_manager.update_state(user_id, step="collecting_service_type")
            return ai_response if ai_response else (
                "Perfect! Now, what type of service do you need?\n\n"
                "1️⃣ Regular Service\n"
                "2️⃣ Major Service\n"
                "3️⃣ Accident Repair\n"
                "4️⃣ Insurance Claim\n"
                "5️⃣ Other\n\n"
                "Please select (1-5):"
            )
        
        elif action == "collect_customer_details":
            # AI determined service type collected, collect customer details
            service_type = update_state.get("service_type") or extracted_data.get("service_type")
            if service_type:
                conversation_manager.update_data(user_id, service_type=service_type)
            
            conversation_manager.update_state(user_id, step="collecting_customer_details")
            return ai_response if ai_response else "Now I need your contact details. Please provide your name:"
        
        elif action == "create_booking":
            # AI determined all details collected, create booking
            customer_name = update_state.get("customer_name") or extracted_data.get("name") or state.data.get("customer_name")
            phone = update_state.get("phone_number") or extracted_data.get("phone") or state.data.get("phone_number")
            
            # Extract phone if in message
            if not phone:
                phone_digits = re.sub(r'\D', '', message)
                if len(phone_digits) >= 10:
                    phone = phone_digits[-10:]  # Take last 10 digits
            
            # Extract name if in message and not already set
            if not customer_name:
                name = message.strip()
                if phone:
                    name = re.sub(r'\d+', '', name).strip()
                if len(name) >= 2:
                    customer_name = name
            
            if not customer_name or not phone:
                conversation_manager.update_data(user_id, customer_name=customer_name, phone_number=phone)
                return ai_response if ai_response else (
                    f"Nice to meet you, {customer_name}! 👋\n\nCould you please share your phone number?" if customer_name
                    else "Please provide your name:"
                )
            
            # All details collected, create booking
            booking_data = {
                "service": state.data.get("service", "Vehicle Servicing & Repairs"),
                "make": state.data.get("make"),
                "model": state.data.get("model"),
                "year": state.data.get("year"),
                "registration_number": state.data.get("registration_number"),
                "service_type": state.data.get("service_type"),
                "customer_name": customer_name,
                "phone_number": phone,
            }
            
            try:
                if car_db:
                    booking_id = await car_db.create_service_booking(
                        customer_name=customer_name,
                        phone_number=phone,
                        make=booking_data["make"],
                        model=booking_data["model"],
                        year=booking_data["year"],
                        registration_number=booking_data["registration_number"],
                        service_type=booking_data["service_type"]
                    )
                    booking_data["booking_id"] = booking_id
                else:
                    booking_data["booking_id"] = f"SB{datetime.now().strftime('%Y%m%d%H%M%S')}"
            except Exception as e:
                print(f"Error creating service booking: {e}")
                booking_data["booking_id"] = f"SB{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            conversation_manager.clear_state(user_id)
            return format_service_booking_confirmation(booking_data)
        
        elif action == "collect_vehicle_details":
            # AI determined we need to collect vehicle details
            if update_state:
                conversation_manager.update_data(user_id, **update_state)
            
            if next_step and next_step != state.step:
                conversation_manager.update_state(user_id, step=next_step)
            
            return ai_response if ai_response else "I'd be happy to help! Could you provide your vehicle details?"
        
        elif action == "go_back":
            # AI determined user wants to go back
            conversation_manager.clear_state(user_id)
            return ai_response if ai_response else (
                "Sure! How can I help you today? 😊\n\n"
                "You can:\n"
                "• Browse used cars\n"
                "• Get car valuation\n"
                "• Calculate EMI\n"
                "• Book a service\n\n"
                "What would you like to do?"
            )
        
        else:
            # Default: use AI response and update state
            if update_state:
                conversation_manager.update_data(user_id, **update_state)
            if next_step:
                conversation_manager.update_state(user_id, step=next_step)
            
            return ai_response if ai_response else "I'm here to help you book a service! How can I assist you?"
    
    except ServiceBookingAnalysisError as e:
        print(f"❌ [service_booking_flow] Analysis error: {e}")
        return "I'm having trouble understanding that. Could you please rephrase? I'm here to help you book a service! 🚗🔧"
    
    except Exception as e:
        print(f"❌ [service_booking_flow] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return "I encountered an unexpected issue. Please try again or contact us directly. I'm here to help you book a service! 🚗🔧"

