"""Car Valuation Flow Handler."""

import re
from typing import Optional, List, Dict, Any
from datetime import datetime
from conversation_state import conversation_manager, ConversationState
from database import car_db
from intent_service import generate_response
from car_valuation_analyzer import (
    process_valuation_message,
    CarValuationAnalysisError,
)
# Cache for brands and fuel types (fetched from database)
_brands_cache: Optional[List[str]] = None
_fuel_types_cache: Optional[List[str]] = None

# Condition multipliers for valuation
CONDITION_MULTIPLIERS = {
    "excellent": 1.0,
    "very good": 0.9,
    "good": 0.8,
    "average": 0.7,
    "fair": 0.6,
    "poor": 0.5,
}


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


async def get_fuel_types_from_db() -> List[str]:
    """Get available fuel types from database."""
    global _fuel_types_cache
    if _fuel_types_cache is None and car_db:
        try:
            # Get fuel types from database or use defaults
            # Search for cars with no filters to get a sample
            cars = await car_db.search_cars(
                brand=None,
                car_type=None,
                min_price=None,
                max_price=None,
                limit=1000
            )
            fuel_types = set()
            for car in cars:
                if car.fuel_type:
                    fuel_types.add(car.fuel_type)
            _fuel_types_cache = sorted(list(fuel_types)) if fuel_types else ["Petrol", "Diesel", "Electric", "CNG", "Hybrid"]
        except Exception as e:
            print(f"Error fetching fuel types from database: {e}")
            _fuel_types_cache = ["Petrol", "Diesel", "Electric", "CNG", "Hybrid"]
    return _fuel_types_cache or ["Petrol", "Diesel", "Electric", "CNG", "Hybrid"]


def clear_brands_cache():
    """Clear brands cache to force refresh from database."""
    global _brands_cache
    _brands_cache = None


def clear_fuel_types_cache():
    """Clear fuel types cache to force refresh from database."""
    global _fuel_types_cache
    _fuel_types_cache = None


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


def extract_condition_from_message(message: str) -> Optional[str]:
    """Extract car condition from message."""
    message_lower = message.lower()
    
    condition_keywords = {
        "excellent": ["excellent", "perfect", "mint", "like new", "showroom"],
        "very good": ["very good", "verygood", "great condition", "almost new"],
        "good": ["good", "well maintained", "decent"],
        "average": ["average", "okay", "ok", "normal", "regular"],
        "fair": ["fair", "decent condition", "usable"],
        "poor": ["poor", "bad", "damaged", "needs repair", "rough"]
    }
    
    for condition, keywords in condition_keywords.items():
        if any(keyword in message_lower for keyword in keywords):
            return condition
    
    return None


async def calculate_car_valuation(
    brand: str,
    model: str,
    year: int,
    fuel_type: str,
    condition: str
) -> Dict[str, Any]:
    """Calculate approximate car valuation based on provided information."""
    try:
        # Try to get base price from database (average price for similar cars)
        base_price = None
        if car_db:
            try:
                # Search for similar cars to get base price
                current_year = datetime.now().year
                age = current_year - year
                
                # Get cars of same brand and model
                similar_cars = await car_db.search_cars(
                    brand=brand,
                    car_type=None,
                    min_price=None,
                    max_price=None,
                    limit=10
                )
                
                if similar_cars:
                    # Filter by model if possible
                    model_cars = [c for c in similar_cars if model.lower() in (c.model or "").lower()]
                    if model_cars:
                        prices = [float(c.price) for c in model_cars if c.price]
                        if prices:
                            base_price = sum(prices) / len(prices)
                    else:
                        prices = [float(c.price) for c in similar_cars if c.price]
                        if prices:
                            base_price = sum(prices) / len(prices)
            except Exception as e:
                print(f"Error getting base price from database: {e}")
        
        # If no base price from database, estimate based on brand and year
        if base_price is None:
            # Rough estimates (in rupees) - can be improved with actual market data
            brand_base_prices = {
                "Tata": 800000,
                "Hyundai": 900000,
                "Maruti": 700000,
                "Mahindra": 850000,
                "Honda": 1000000,
                "Toyota": 1100000,
                "Ford": 950000,
                "Renault": 800000,
                "Skoda": 1200000,
                "Nissan": 900000,
            }
            base_price = brand_base_prices.get(brand, 800000)
        
        # Apply depreciation based on age
        current_year = datetime.now().year
        age = current_year - year
        
        # Depreciation: ~10% per year for first 5 years, then ~5% per year
        if age <= 5:
            depreciation_factor = 1.0 - (age * 0.10)
        else:
            depreciation_factor = 0.5 - ((age - 5) * 0.05)
        
        depreciation_factor = max(0.2, depreciation_factor)  # Minimum 20% of original value
        
        # Apply condition multiplier
        condition_lower = condition.lower()
        condition_mult = CONDITION_MULTIPLIERS.get(condition_lower, 0.7)
        
        # Calculate final valuation (ensure base_price is float)
        base_price = float(base_price) if base_price else 800000.0
        depreciated_price = base_price * depreciation_factor
        final_valuation = depreciated_price * condition_mult
        
        # Round to nearest 1000
        final_valuation = round(final_valuation / 1000) * 1000
        
        return {
            "base_price": base_price,
            "depreciation_factor": depreciation_factor,
            "condition_multiplier": condition_mult,
            "final_valuation": final_valuation,
            "valuation_lakhs": final_valuation / 100000,
            "age_years": age
        }
        
    except Exception as e:
        print(f"Error calculating valuation: {e}")
        return {
            "error": str(e),
            "final_valuation": None
        }


def format_valuation_result(valuation_data: Dict[str, Any], brand: str, model: str, year: int, fuel_type: str, condition: str) -> str:
    """Format valuation result for display."""
    if valuation_data.get("error") or valuation_data.get("final_valuation") is None:
        return (
            "I encountered an issue calculating the valuation. "
            "Please try again or contact us for a detailed valuation."
        )
    
    valuation = valuation_data["final_valuation"]
    valuation_lakhs = valuation_data["valuation_lakhs"]
    age = valuation_data["age_years"]
    
    message = (
        f"📊 *Car Valuation Result*\n\n"
        f"*Car Details:*\n"
        f"• Brand: {brand}\n"
        f"• Model: {model}\n"
        f"• Year: {year} ({age} years old)\n"
        f"• Fuel Type: {fuel_type}\n"
        f"• Condition: {condition.title()}\n\n"
        f"*Approximate Valuation:*\n"
        f"💰 ₹{valuation:,.0f} ({valuation_lakhs:.2f} Lakh)\n\n"
        f"*Note:* This is an approximate valuation based on the information provided. "
        f"For a more accurate valuation, we recommend a physical inspection.\n\n"
        f"Would you like to:\n"
        f"1️⃣ Value another car\n"
        f"2️⃣ Get more details about this valuation\n"
        f"3️⃣ Back to main menu"
    )
    
    return message


def _interpret_post_valuation_choice(message: str) -> Optional[int]:
    """Map quick-reply style inputs (1/2/3, emoji, words) to menu options."""
    if not message:
        return None
    
    stripped = message.strip().lower()
    
    # Direct numeric selections like "1", "2.", "(3)"
    numeric_match = re.match(r"^\s*([123])[\s\.\)\(]*$", stripped)
    if numeric_match:
        return int(numeric_match.group(1))
    
    mapping = {
        1: ["one", "option 1", "choice 1", "value another", "value another car", "another car", "1️⃣"],
        2: ["two", "option 2", "choice 2", "more detail", "details", "get more details", "2️⃣"],
        3: ["three", "option 3", "choice 3", "main menu", "back to menu", "back to main menu", "3️⃣"],
    }
    
    for option, keywords in mapping.items():
        for keyword in keywords:
            if keyword in stripped:
                return option
    
    return None


def _format_additional_details_message(state_data: Dict[str, Any]) -> str:
    """Provide a more detailed explanation of the valuation that was calculated."""
    valuation = state_data.get("valuation") or {}
    brand = state_data.get("brand") or "your car"
    model = state_data.get("model") or ""
    year = state_data.get("year")
    fuel_type = state_data.get("fuel_type")
    condition = state_data.get("condition")
    
    base_price = valuation.get("base_price")
    depreciation_factor = valuation.get("depreciation_factor")
    condition_multiplier = valuation.get("condition_multiplier")
    final_value = valuation.get("final_valuation")
    age_years = valuation.get("age_years")
    
    lines = ["Here's how I arrived at the estimate:"]
    
    if base_price:
        lines.append(f"• Average price for similar cars: ₹{base_price:,.0f}")
    if age_years is not None:
        lines.append(f"• Estimated age: {age_years} year(s), depreciation factor {depreciation_factor:.2f}" if depreciation_factor is not None else f"• Estimated age: {age_years} year(s)")
    if condition and condition_multiplier is not None:
        lines.append(f"• Condition adjustment ({condition.title()}): ×{condition_multiplier:.2f}")
    if final_value:
        lines.append(f"• Final estimated value: ₹{final_value:,.0f}")
    
    details_message = (
        f"📝 *Detailed Valuation Breakdown*\n"
        f"For {brand} {model} {f'({year})' if year else ''} {fuel_type or ''}:\n"
        + "\n".join(lines)
        + "\n\nWould you like to:\n"
        "1️⃣ Value another car\n"
        "2️⃣ Ask more about this valuation\n"
        "3️⃣ Back to main menu"
    )
    
    return details_message


async def handle_car_valuation_flow(
    user_id: str = "default_user",
    message: str = "",
    intent_result: Any = None   
) -> str:
    """Handle the car valuation flow using AI-driven system prompts."""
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
    
    # Get available brands and fuel types from database
    available_brands = await get_brands_from_db()
    available_fuel_types = await get_fuel_types_from_db()
    
    # Handle quick numeric selections when showing a valuation result
    if state and state.flow_name == "car_valuation" and state.step == "showing_valuation":
        choice = _interpret_post_valuation_choice(message)
        if choice == 1:
            conversation_manager.update_state(user_id, step="collecting_info")
            conversation_manager.update_data(
                user_id,
                brand=None,
                model=None,
                year=None,
                fuel_type=None,
                condition=None,
                valuation=None
            )
            return "Okay, let's value another car. Please provide the details of the car you'd like to value."
        if choice == 2:
            if state.data and state.data.get("valuation"):
                return _format_additional_details_message(state.data)
            return "I don't seem to have the valuation details saved. Could you share the car information again so I can recompute it?"
        if choice == 3:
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
    
    # Initialize flow if not already started
    # If switching from another flow, clear old state first
    if state is None or state.flow_name != "car_valuation":
        if state is not None and state.flow_name != "car_valuation":
            print(f"🔄 [car_valuation_flow] Switching from {state.flow_name} to car_valuation - clearing old state")
            conversation_manager.clear_state(user_id)
        # Create fresh state for car_valuation flow
        conversation_manager.set_state(
            user_id,
            ConversationState(
                user_id=user_id,
                flow_name="car_valuation",
                step="collecting_info",
                data={}  # Ensure fresh empty data dictionary
            )
        )
        state = conversation_manager.get_state(user_id)
        print(f"🔵 [car_valuation_flow] State after init: flow={state.flow_name if state else 'None'}, step={state.step if state else 'None'}, data_keys={list(state.data.keys()) if state and state.data else []}")
    
    # Use AI to process the message and make decisions
    try:
        ai_result = await process_valuation_message(
            message=message,
            conversation_context={
                "step": state.step,
                "data": state.data
            },
            available_brands=available_brands,
            available_fuel_types=available_fuel_types,
        )
        
        action = ai_result.get("action")
        extracted_data = ai_result.get("extracted_data", {})
        next_step = ai_result.get("next_step")
        update_state = ai_result.get("update_state", {})
        ai_response = ai_result.get("response", "")
        
        print(f"🤖 [car_valuation_flow] AI Decision - Action: {action}, Next Step: {next_step}")
        
        # Execute action based on AI's decision
        if action == "calculate_valuation":
            # AI determined all info collected, calculate valuation
            brand = update_state.get("brand") or state.data.get("brand")
            model = update_state.get("model") or state.data.get("model") or "Unknown Model"
            year = update_state.get("year") or state.data.get("year")
            fuel_type = update_state.get("fuel_type") or state.data.get("fuel_type")
            condition = update_state.get("condition") or state.data.get("condition")
            
            # Validate required fields
            if not brand or not year or not fuel_type or not condition:
                conversation_manager.update_data(user_id, **update_state)
                return ai_response if ai_response else "I need all the information to calculate the valuation. Please provide brand, year, fuel type, and condition."
            
            # Validate year
            current_year = datetime.now().year
            if year < 1990 or year > current_year:
                return f"Please provide a valid year between 1990 and {current_year}."
            
            try:
                valuation_data = await calculate_car_valuation(
                    brand=brand,
                    model=model,
                    year=year,
                    fuel_type=fuel_type,
                    condition=condition
                )
                
                if not valuation_data or valuation_data.get("final_valuation") is None:
                    return ai_response if ai_response else (
                        "I encountered an issue calculating the valuation. "
                        "Please try again or contact us for a detailed valuation."
                    )
                
                # Store valuation and update state
                conversation_manager.update_data(user_id, valuation=valuation_data, **update_state)
                conversation_manager.update_state(user_id, step="showing_valuation")
                
                return format_valuation_result(valuation_data, brand, model, year, fuel_type, condition)
                
            except Exception as e:
                print(f"Error calculating valuation: {e}")
                return f"I encountered an issue calculating the valuation. Please try again later. Error: {str(e)}"
        
        elif action == "reset_criteria" or action == "value_another":
            # AI determined user wants to reset/start over
            conversation_manager.update_state(user_id, step="collecting_info")
            conversation_manager.update_data(
                user_id,
                brand=None,
                model=None,
                year=None,
                fuel_type=None,
                condition=None,
                valuation=None
            )
            return ai_response if ai_response else "Great! Let's value another car! 🚗\n\nWhich brand is your car?"
        
        elif action == "collect_info":
            # AI determined we need to collect more information
            if update_state:
                conversation_manager.update_data(user_id, **update_state)
            
            if next_step and next_step != state.step:
                conversation_manager.update_state(user_id, step=next_step)
            
            return ai_response if ai_response else "I'd be happy to help! Could you provide more details?"
        
        else:
            # Default: use AI response and update state
            if update_state:
                conversation_manager.update_data(user_id, **update_state)
            if next_step:
                conversation_manager.update_state(user_id, step=next_step)
            
            return ai_response if ai_response else "I'm here to help you value your car! How can I assist you?"
    
    except CarValuationAnalysisError as e:
        print(f"❌ [car_valuation_flow] Analysis error: {e}")
        return "I'm having trouble understanding that. Could you please rephrase? I'm here to help you value your car! 🚗💰"
    
    except Exception as e:
        print(f"❌ [car_valuation_flow] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return "I encountered an unexpected issue. Please try again or contact us directly. I'm here to help you value your car! 🚗💰"

