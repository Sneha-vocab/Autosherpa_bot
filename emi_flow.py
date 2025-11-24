"""EMI (Equated Monthly Installment) Flow Handler."""

import re
import math
from typing import Optional, List, Dict, Any
from conversation_state import conversation_manager, ConversationState
from database import car_db, Car
from intent_service import generate_response
from emi_analyzer import (
    process_emi_message,
    EMIAnalysisError,
)

# Standard interest rates (annual) - can be configured
DEFAULT_INTEREST_RATE = 9.5  # 9.5% per annum
EMI_TENURE_OPTIONS = [12, 24, 36, 48, 60, 72]  # months


async def get_brands_from_db() -> List[str]:
    """Get available brands from database."""
    if car_db:
        try:
            return await car_db.get_available_brands()
        except Exception as e:
            print(f"Error fetching brands from database: {e}")
            return []
    return []


def extract_down_payment_from_message(message: str) -> Optional[float]:
    """Extract down payment amount from message. Returns amount in rupees."""
    message_lower = message.lower()
    
    # Look for patterns like "5 lakh", "500000", "5-10 lakh", "under 5 lakh"
    patterns = [
        r'(\d+)\s*lakh',
        r'(\d+)\s*lac',
        r'₹?\s*(\d{1,2}[,\d]*)\s*lakh',
        r'₹?\s*(\d{4,})',  # Direct rupee amount (4+ digits)
        r'(\d+)\s*thousand',
        r'(\d+)\s*k',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, message_lower)
        if match:
            amount = match.group(1).replace(',', '')
            try:
                amount_float = float(amount)
                # If it's a small number (< 100), assume it's in lakhs
                if amount_float < 100:
                    return amount_float * 100000  # Convert lakhs to rupees
                elif amount_float < 10000:
                    # Could be in thousands or lakhs - check context
                    if 'lakh' in message_lower or 'lac' in message_lower:
                        return amount_float * 100000
                    else:
                        return amount_float * 1000
                else:
                    return amount_float
            except ValueError:
                continue
    
    return None


def calculate_emi(principal: float, annual_rate: float, tenure_months: int) -> Dict[str, Any]:
    """Calculate EMI using the standard formula.
    
    Formula: EMI = [P × R × (1+R)^N] / [(1+R)^N - 1]
    Where:
    P = Principal amount (loan amount)
    R = Monthly interest rate (annual_rate / 12 / 100)
    N = Number of months
    
    Returns:
        {
            "emi": float,
            "total_amount": float,
            "total_interest": float,
            "principal": float,
            "rate": float,
            "tenure_months": int
        }
    """
    if principal <= 0 or tenure_months <= 0:
        return {
            "emi": 0,
            "total_amount": 0,
            "total_interest": 0,
            "principal": principal,
            "rate": annual_rate,
            "tenure_months": tenure_months
        }
    
    monthly_rate = annual_rate / 12 / 100  # Convert annual % to monthly decimal
    
    if monthly_rate == 0:
        # No interest - simple division
        emi = principal / tenure_months
    else:
        # Standard EMI formula
        emi = (principal * monthly_rate * (1 + monthly_rate) ** tenure_months) / \
              ((1 + monthly_rate) ** tenure_months - 1)
    
    total_amount = emi * tenure_months
    total_interest = total_amount - principal
    
    return {
        "emi": round(emi, 2),
        "total_amount": round(total_amount, 2),
        "total_interest": round(total_interest, 2),
        "principal": principal,
        "rate": annual_rate,
        "tenure_months": tenure_months
    }


def format_emi_options(car: Dict[str, Any], down_payment: float, interest_rate: float = DEFAULT_INTEREST_RATE) -> str:
    """Format EMI options for different tenures."""
    car_price = car.get("price", 0)
    if car_price <= 0:
        return "I couldn't find the car price. Please select a valid car."
    
    loan_amount = car_price - down_payment
    
    if loan_amount <= 0:
        return (
            f"Your down payment of ₹{down_payment:,.0f} is equal to or more than the car price of ₹{car_price:,.0f}. "
            f"No loan is needed! 🎉"
        )
    
    message = (
        f"📊 *EMI Options for {car.get('brand', 'N/A')} {car.get('model', 'N/A')}*\n\n"
        f"*Car Price:* ₹{car_price:,.0f}\n"
        f"*Down Payment:* ₹{down_payment:,.0f}\n"
        f"*Loan Amount:* ₹{loan_amount:,.0f}\n"
        f"*Interest Rate:* {interest_rate}% per annum\n\n"
        f"*EMI Options:*\n\n"
    )
    
    for tenure in EMI_TENURE_OPTIONS:
        emi_data = calculate_emi(loan_amount, interest_rate, tenure)
        emi = emi_data["emi"]
        total_interest = emi_data["total_interest"]
        
        years = tenure // 12
        months = tenure % 12
        tenure_display = f"{years} years" if months == 0 else f"{years} years {months} months" if years > 0 else f"{months} months"
        
        message += f"*{tenure} months* ({tenure_display}):\n"
        message += f"   💰 Monthly EMI: ₹{emi:,.0f}\n"
        message += f"   📈 Total Interest: ₹{total_interest:,.0f}\n"
        message += f"   💵 Total Amount: ₹{emi_data['total_amount']:,.0f}\n\n"
    
    message += "Please select a tenure option (12, 24, 36, 48, 60, or 72 months) to proceed."
    
    return message


def format_emi_result(car: Dict[str, Any], down_payment: float, tenure: int, emi_data: Dict[str, Any], interest_rate: float = DEFAULT_INTEREST_RATE) -> str:
    """Format final EMI calculation result."""
    car_price = car.get("price", 0)
    loan_amount = emi_data["principal"]
    emi = emi_data["emi"]
    total_amount = emi_data["total_amount"]
    total_interest = emi_data["total_interest"]
    
    years = tenure // 12
    months = tenure % 12
    tenure_display = f"{years} years" if months == 0 else f"{years} years {months} months" if years > 0 else f"{months} months"
    
    message = (
        f"💰 *EMI Calculation Result*\n\n"
        f"*Car Details:*\n"
        f"• {car.get('brand', 'N/A')} {car.get('model', 'N/A')}\n"
        f"• Price: ₹{car_price:,.0f}\n\n"
        f"*Loan Details:*\n"
        f"• Down Payment: ₹{down_payment:,.0f}\n"
        f"• Loan Amount: ₹{loan_amount:,.0f}\n"
        f"• Interest Rate: {interest_rate}% per annum\n"
        f"• Tenure: {tenure} months ({tenure_display})\n\n"
        f"*Monthly EMI:*\n"
        f"💵 ₹{emi:,.0f} per month\n\n"
        f"*Breakdown:*\n"
        f"• Total Amount Payable: ₹{total_amount:,.0f}\n"
        f"• Total Interest: ₹{total_interest:,.0f}\n\n"
        f"*Note:* This is an approximate calculation. Final EMI may vary based on your credit profile and bank policies.\n\n"
        f"Would you like to:\n"
        f"1️⃣ Calculate EMI for another car\n"
        f"2️⃣ Change down payment or tenure\n"
        f"3️⃣ Get more information"
    )
    
    return message


async def handle_emi_flow(
    user_id: str,
    message: str,
    intent_result: Any
) -> str:
    """Handle the EMI calculation flow using AI-driven system prompts."""
    state = conversation_manager.get_state(user_id)
    
    # Check for exit/back to main menu (whole word match only)
    message_lower = message.lower().strip()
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
    # If switching from another flow, clear old state first (except if coming from browse_car with selected_car)
    if state is None or state.flow_name != "emi":
        # Check if car was passed from browse flow before clearing
        selected_car = None
        if state is not None:
            if state.flow_name == "browse_car":
                # Preserve selected_car when switching from browse_car
                selected_car = state.data.get("selected_car")
                print(f"🔄 [emi_flow] Switching from browse_car to emi - preserving selected_car if available")
            else:
                # Clear old state when switching from other flows
                print(f"🔄 [emi_flow] Switching from {state.flow_name} to emi - clearing old state")
                conversation_manager.clear_state(user_id)
        
        # Create fresh state for emi flow
        conversation_manager.set_state(
            user_id,
            ConversationState(
                user_id=user_id,
                flow_name="emi",
                step="down_payment" if selected_car else "selecting_car",
                data={
                    "selected_car": selected_car,
                    "down_payment": None,
                    "tenure": None,
                }
            )
        )
        state = conversation_manager.get_state(user_id)
        print(f"🔵 [emi_flow] State after init: flow={state.flow_name if state else 'None'}, step={state.step if state else 'None'}, data_keys={list(state.data.keys()) if state and state.data else []}")
    
    # Get available cars if in selecting_car step
    available_cars = None
    if state.step == "selecting_car":
        # Could get cars from browse flow or search
        pass
    
    # Use AI to process the message and make decisions
    try:
        ai_result = await process_emi_message(
            message=message,
            conversation_context={
                "step": state.step,
                "data": state.data
            },
            available_cars=available_cars,
        )
        
        action = ai_result.get("action")
        extracted_data = ai_result.get("extracted_data", {})
        next_step = ai_result.get("next_step")
        update_state = ai_result.get("update_state", {})
        ai_response = ai_result.get("response", "")
        
        print(f"🤖 [emi_flow] AI Decision - Action: {action}, Next Step: {next_step}")
        
        # Execute action based on AI's decision
        if action == "select_car":
            # AI determined user selected a car
            car_number = extracted_data.get("car_number")
            # Note: In EMI flow, car is usually passed from browse flow
            # This action would be used if we show cars in EMI flow
            if update_state.get("selected_car"):
                conversation_manager.update_data(user_id, **update_state)
                conversation_manager.update_state(user_id, step="down_payment")
                return ai_response if ai_response else "Great! Now let's calculate your EMI. What's your down payment amount?"
        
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
                    return "No problem! We'll stay here. To calculate EMI, please select a car first. You can browse cars or tell me the brand and model."
                else:
                    # Unclear response - ask again
                    return pending_switch.get("confirmation_message", "Would you like to browse cars first? (Yes/No)")
            
            # Check if confirmation is needed
            if needs_confirmation:
                # Store pending switch and ask for confirmation
                confirmation_msg = ai_result.get("confirmation_message") or (
                    "I see you mentioned browsing cars. Would you like to switch to browsing cars now?\n\n"
                    "Please reply with 'Yes' to browse cars, or 'No' to continue with EMI calculation."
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
        
        elif action == "collect_tenure":
            # AI determined down payment collected, show tenure options
            down_payment = update_state.get("down_payment") or extracted_data.get("down_payment") or state.data.get("down_payment")
            selected_car = state.data.get("selected_car")
            
            if not selected_car:
                return "I don't see a selected car. Please select a car first."
            
            if not down_payment:
                conversation_manager.update_data(user_id, **update_state)
                return ai_response if ai_response else "What's your down payment amount?"
            
            # Validate down payment
            car_price = selected_car.get("price", 0)
            if down_payment >= car_price:
                return f"Your down payment of ₹{down_payment:,.0f} is more than the car price of ₹{car_price:,.0f}. Please enter a lower amount."
            
            conversation_manager.update_data(user_id, down_payment=down_payment, **update_state)
            conversation_manager.update_state(user_id, step="selecting_tenure")
            
            return format_emi_options(selected_car, down_payment)
        
        elif action == "calculate_emi":
            # AI determined tenure selected, calculate EMI
            tenure = update_state.get("tenure") or extracted_data.get("tenure") or state.data.get("tenure")
            selected_car = state.data.get("selected_car")
            down_payment = state.data.get("down_payment")
            
            if not selected_car or not down_payment:
                return "I need the car and down payment information. Let's start over."
            
            if not tenure or tenure not in EMI_TENURE_OPTIONS:
                # Try to extract from message
                try:
                    tenure = int(message.lower().strip())
                    if tenure not in EMI_TENURE_OPTIONS:
                        return f"Please select a valid tenure: {', '.join(map(str, EMI_TENURE_OPTIONS))} months"
                except ValueError:
                    return f"Please select a tenure from: {', '.join(map(str, EMI_TENURE_OPTIONS))} months"
            
            # Calculate EMI
            car_price = selected_car.get("price", 0)
            loan_amount = car_price - down_payment
            
            if loan_amount <= 0:
                return f"Your down payment of ₹{down_payment:,.0f} is equal to or more than the car price. No loan needed! 🎉"
            
            emi_data = calculate_emi(loan_amount, DEFAULT_INTEREST_RATE, tenure)
            
            conversation_manager.update_data(user_id, tenure=tenure, emi_data=emi_data, **update_state)
            conversation_manager.update_state(user_id, step="showing_emi")
            
            return format_emi_result(selected_car, down_payment, tenure, emi_data)
        
        elif action == "collect_down_payment":
            # AI determined we need to collect down payment
            if update_state:
                conversation_manager.update_data(user_id, **update_state)
            
            return ai_response if ai_response else "What's your down payment amount? (in rupees or lakhs)"
        
        elif action == "calculate_another" or action == "change_parameters":
            # AI determined user wants to restart or change
            if action == "calculate_another":
                conversation_manager.update_state(user_id, step="selecting_car")
                conversation_manager.update_data(user_id, selected_car=None, down_payment=None, tenure=None, emi_data=None)
            else:
                conversation_manager.update_state(user_id, step="down_payment")
                conversation_manager.update_data(user_id, tenure=None, emi_data=None)
            
            return ai_response if ai_response else "No problem! Let's start over. What's your down payment amount?"
        
        else:
            # Default: use AI response and update state
            if update_state:
                conversation_manager.update_data(user_id, **update_state)
            if next_step:
                conversation_manager.update_state(user_id, step=next_step)
            
            return ai_response if ai_response else "I'm here to help you calculate EMI! How can I assist you?"
    
    except EMIAnalysisError as e:
        print(f"❌ [emi_flow] Analysis error: {e}")
        return "I'm having trouble understanding that. Could you please rephrase? I'm here to help you calculate EMI! 💰"
    
    except Exception as e:
        print(f"❌ [emi_flow] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return "I encountered an unexpected issue. Please try again or contact us directly. I'm here to help you calculate EMI! 💰"

