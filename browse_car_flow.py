"""Browse Used Car Flow Handler - AI-Driven with System Prompts."""

import re
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple

from dateutil import parser as date_parser

from conversation_state import conversation_manager, ConversationState

MIN_REASONABLE_BUDGET_RUPEES = 100000  
MAX_REASONABLE_BUDGET_RUPEES = 100000000  

# These keywords are also documented in system prompts for AI awareness
ALL_BRAND_KEYWORDS = {
    "all brand",
    "all brands",
    "any brand",
    "any brands",
    "all makes",
    "any make",
    "no specific brand",
    "no brand preference",
    "doesn't matter brand",
    "brand doesn't matter",
}

ALL_TYPE_KEYWORDS = {
    "all type",
    "all types",
    "any type",
    "any car type",
    "no specific type",
    "no type preference",
    "type doesn't matter",
    "doesn't matter type",
}

STANDARD_ALL_BRANDS_LABEL = "All brands"
STANDARD_ALL_TYPES_LABEL = "All types"

# Use-case suggestions are also documented in system prompts
USE_CASE_SUGGESTIONS = [
    {
        "id": "family_suv",
        "keywords": ["family", "kids", "child", "children", "spacious", "road trip", "luggage", "parents"],
        "car_type": "SUV",
        "text": (
            "Since you mentioned family drives, spacious SUV work best. "
            "Share your preferred brand and budget so I can shortlist the most comfortable ones."
        ),
    },
    {
        "id": "sporty_drive",
        "keywords": ["sport", "sports", "sporty", "performance", "fast", "spirited"],
        "car_type": "Coupe",
        "text": (
            "For a sporty experience, coupes and fastbacks shine. "
            "Volkswagen Polo GT, Skoda Octavia RS, or BMW 3 Series GT could fit that vibe. "
            "Tell me your budget and brand preference so I can surface the exciting picks."
        ),
    },
    {
        "id": "city_commute",
        "keywords": ["city", "traffic", "compact", "daily commute", "parking"],
        "car_type": "Hatchback",
        "text": (
            "For city commutes and tight parking spots, premium hatchbacks like Hyundai i20, "
            "Maruti Baleno, or Tata Altroz are super convenient. "
            "Let me know the budget and brand you prefer so I can fetch the best city-friendly cars."
        ),
    },
]

# Showroom details are also documented in system prompts for test drive booking
SHOWROOM_DETAILS = (
    "🏢 *Main Showroom - MG Road, Bangalore*\n"
    "📍 Address: 123 MG Road, Bangalore - 560001\n"
    "📞 Phone: +91-9876543210\n"
    "🕐 Timings: Mon-Sat 9:00 AM - 8:00 PM, Sun 10:00 AM - 6:00 PM\n\n"
    "🏢 *Branch - Electronic City*\n"
    "📍 Address: 456 Hosur Road, Electronic City - 560100\n"
    "📞 Phone: +91-9876543211\n"
    "🕐 Timings: Mon-Sat 9:00 AM - 8:00 PM"
)


def parse_test_drive_date(text: str) -> Optional[str]:
    """Parse free-form user text into a YYYY-MM-DD string.
    
    NOTE: Date keywords are also documented in system prompts for AI awareness.
    This function provides code-level parsing as a fallback.
    """
    if not text:
        return None
    
    text_lower = text.strip().lower()
    today = datetime.now().date()
    
    # Date keywords (also in system prompts)
    keyword_map = {
        "today": today,
        "tomorrow": today + timedelta(days=1),
        "day after tomorrow": today + timedelta(days=2),
        "day-after-tomorrow": today + timedelta(days=2),
        "next week": today + timedelta(days=7),
        "next weekend": today + timedelta(days=(5 - today.weekday()) % 7 + 5),
    }
    
    for key, value in keyword_map.items():
        if key in text_lower:
            return value.strftime("%Y-%m-%d")
    
    try:
        parsed = date_parser.parse(text, dayfirst=True, fuzzy=True).date()
        if parsed < today:
            parsed += timedelta(days=7)
        return parsed.strftime("%Y-%m-%d")
    except (ValueError, OverflowError, TypeError):
        return None


def parse_test_drive_time(text: str) -> Optional[str]:
    """Parse free-form time text into a friendly slot string.
    
    NOTE: Time slot mappings are also documented in system prompts for AI awareness.
    This function provides code-level parsing as a fallback.
    """
    if not text:
        return None
    
    text_lower = text.strip().lower()
    # Time slot mappings (also in system prompts)
    keyword_slots = {
        ("morning", "before noon"): "10:00 AM - 12:00 PM",
        ("afternoon", "after lunch"): "1:00 PM - 3:00 PM",
        ("evening", "after work", "late afternoon"): "4:00 PM - 6:00 PM",
        ("night", "late night"): "7:00 PM - 8:00 PM",
    }
    
    for keywords, slot in keyword_slots.items():
        if any(keyword in text_lower for keyword in keywords):
            return slot
    
    try:
        parsed_dt = date_parser.parse(text, fuzzy=True)
        return parsed_dt.strftime("%I:%M %p")
    except (ValueError, OverflowError, TypeError):
        return None


def normalize_indian_phone_number(value: Any) -> Tuple[Optional[str], Optional[str]]:
    """Return 10-digit Indian mobile number or an error message.
    
    NOTE: Phone validation rules (10 digits) are also documented in system prompts.
    This function provides code-level validation for security and consistency.
    """
    if value is None:
        return None, "Please share a valid 10-digit Indian mobile number (e.g., 9876543210)."
    
    digits_only = re.sub(r"\D", "", str(value))
    if len(digits_only) != 10:
        return None, "Please share a valid 10-digit Indian mobile number (e.g., 9876543210)."
    
    return digits_only, None


def normalize_name(value: Any) -> Tuple[Optional[str], Optional[str]]:
    """Return the provided name with minimal checks."""
    if value is None:
        return None, "Please share your name."
    
    name_str = str(value).strip()
    if not name_str:
        return None, "Please share your name."
    
    return name_str, None


def format_test_drive_date(date_str: Optional[str]) -> Optional[str]:
    """Convert stored YYYY-MM-DD string into a friendly date."""
    if not date_str:
        return None
    try:
        parsed = datetime.strptime(date_str, "%Y-%m-%d")
        return parsed.strftime("%A, %d %B %Y")
    except ValueError:
        return date_str

def normalize_budget(budget):
    """Normalize budget to a single float value in rupees.
    
    Args:
        budget: Can be int, float, list, tuple, or None
        
    Returns:
        Float value in rupees, or None if invalid
    """
    if budget is None:
        return None
    
    if isinstance(budget, (int, float)):
        # Single value - return as float
        value = float(budget)
        if value <= 0:
            return None
        if value > MAX_REASONABLE_BUDGET_RUPEES:
            return None
        return value
    elif isinstance(budget, (list, tuple)):
        # If it's a list/tuple, take the first non-None value, or max if both exist
        if len(budget) >= 1:
            # For ranges like "5 to 10 lakh", use the max value (10 lakh)
            # For "under 10 lakh", use the max value
            # For "above 5 lakh", use the min value
            if len(budget) == 2:
                min_val, max_val = budget[0], budget[1]
                # Prefer max_val if available (for "under X" or "X to Y"), otherwise min_val
                if max_val is not None:
                    value = float(max_val)
                elif min_val is not None:
                    value = float(min_val)
                else:
                    value = None
                if value is not None:
                    if value <= 0 or value > MAX_REASONABLE_BUDGET_RUPEES:
                        return None
                    return value
            elif len(budget) == 1:
                val = budget[0]
                if val is None:
                    return None
                value = float(val)
                if value <= 0 or value > MAX_REASONABLE_BUDGET_RUPEES:
                    return None
                return value
    
    return None


def is_budget_value_valid(value: Any) -> bool:
    """Check whether a stored budget value is usable for searches."""
    return isinstance(value, (int, float)) and value >= MIN_REASONABLE_BUDGET_RUPEES


def format_rupees(amount: float) -> str:
    """Return human friendly rupee representation."""
    return f"₹{amount:,.0f}"


def _detect_small_rupee_amount(message: str) -> Optional[float]:
    """Return rupee amount if user mentioned rupees below the minimum threshold."""
    if not message:
        return None
    text = message.lower()
    # If user already mentioned lakh/lac/l, treat it as lakhs, not rupees
    if re.search(r"\b(lakh|lakhs?|lac|lacs|l)\b", text):
        return None
    if not re.search(r"(₹|rs\.?|rupee)", text):
        return None
    rupee_pattern = re.compile(
        r"(?:₹\s*|rs\.?\s*|rupees?\s*)(\d[\d,]*(?:\.\d+)?)|"
        r"(\d[\d,]*(?:\.\d+)?)\s*(?:₹|rs\.?|rupees?)",
        re.IGNORECASE,
    )
    match = rupee_pattern.search(message)
    if not match:
        return None
    raw_value = match.group(1) or match.group(2)
    if not raw_value:
        return None
    numeric = float(raw_value.replace(",", ""))
    if numeric >= MIN_REASONABLE_BUDGET_RUPEES:
        return None
    return numeric


def _reset_test_drive_data(user_id: str) -> None:
    """Clear all stored test drive data for the user."""
    conversation_manager.update_data(
        user_id,
        test_drive_name=None,
        test_drive_phone=None,
        test_drive_has_dl=None,
        test_drive_location=None,
        test_drive_home_address=None,
        test_drive_date=None,
        test_drive_time=None,
    )
from database import car_db, Car
from browse_car_analyzer import (
    process_browse_car_message,
    BrowseCarAnalysisError,
)


# Cache for brands and car types
_brands_cache: Optional[List[str]] = None
_car_types_cache: Optional[List[str]] = None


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


async def get_car_types_from_db() -> List[str]:
    """Get available car types from database."""
    global _car_types_cache
    if _car_types_cache is None and car_db:
        try:
            _car_types_cache = await car_db.get_available_car_types()
        except Exception as e:
            print(f"Error fetching car types from database: {e}")
            _car_types_cache = []
    return _car_types_cache or []


def format_car_list(cars: List[Car], total_count: Optional[int] = None) -> str:
    """Format list of cars for display."""
    if not cars:
        return "Sorry, I couldn't find any cars matching your criteria. Would you like to adjust your search?"
    
    shown_count = len(cars)
    message = f"Great! I found {shown_count} car(s) for you"
    
    if total_count and total_count > shown_count:
        message += f" (showing {shown_count} of {total_count} available)"
    
    message += ":\n\n"
    
    for idx, car in enumerate(cars, start=1):
        price_lakhs = (car.price or 0) / 100000
        year_str = f"({car.year})" if car.year else ""
        variant_str = f" {car.variant}" if car.variant else ""
        
        message += f"*{idx}. {car.brand or 'N/A'} {car.model or 'N/A'}{variant_str} {year_str}*\n"
        message += f"   💰 Price: ₹{price_lakhs:.2f} Lakh\n"
        if car.type:
            message += f"   🚗 Type: {car.type}\n"
        if car.fuel_type:
            message += f"   ⛽ Fuel: {car.fuel_type}\n"
        if car.transmission:
            message += f"   🔧 Transmission: {car.transmission}\n"
        if car.mileage:
            message += f"   📊 Mileage: {car.mileage:,} km\n"
        if car.registration_number:
            message += f"   🆔 Reg: {car.registration_number}\n"
        message += "\n"
    
    message += "Please select the *serial number* (1, 2, 3, etc.) of the car you want to select, or type 'change' to modify your search criteria."
    
    return message


def _has_complete_search_criteria(data: Optional[Dict[str, Any]]) -> bool:
    """Return True when brand, car_type, and a valid budget are all stored."""
    if not data:
        return False
    
    budget = data.get("budget")
    brand = data.get("brand")
    car_type = data.get("car_type")
    
    if not is_budget_value_valid(budget):
        return False
    if not brand:
        return False
    if not car_type:
        return False
    return True


async def _run_car_search(
    user_id: str,
    update_state: Optional[Dict[str, Any]],
    extracted_data: Optional[Dict[str, Any]],
    ai_response: Optional[str],
    available_brands: List[str],
    available_types: List[str],
) -> str:
    """Centralized logic that performs the actual car search workflow."""
    update_state = update_state or {}
    extracted_data = extracted_data or {}
    state = conversation_manager.get_state(user_id)
    needs_adjustment = bool(state.data.get("search_needs_adjustment"))
    new_info_provided = any(
        update_state.get(field) is not None for field in ["brand", "car_type", "budget"]
    ) or any(
        extracted_data.get(field) is not None for field in ["brand", "car_type", "budget"]
    )

    if needs_adjustment and not new_info_provided:
        prompt_text = (
            "Let's tweak the search! Please let me know which detail you'd like to change—"
            "brand, budget, or car type—so I can look for different options."
        )
        conversation_manager.update_state(user_id, step="collecting_criteria")
        return ai_response or prompt_text

    if update_state:
        if needs_adjustment and new_info_provided:
            update_state["search_needs_adjustment"] = False
        conversation_manager.update_data(user_id, **update_state)
        state = conversation_manager.get_state(user_id)
        needs_adjustment = bool(state.data.get("search_needs_adjustment"))
    elif needs_adjustment and new_info_provided:
        conversation_manager.update_data(user_id, search_needs_adjustment=False)
        state = conversation_manager.get_state(user_id)
        needs_adjustment = False
    
    brand_value = update_state.get("brand") if "brand" in update_state else state.data.get("brand")
    car_type_value = update_state.get("car_type") if "car_type" in update_state else state.data.get("car_type")
    
    brand_for_query: Optional[str] = None
    is_brand_provided = False
    if isinstance(brand_value, str) and brand_value.strip():
        is_brand_provided = True
        if not is_all_brands_choice(brand_value):
            brand_for_query = brand_value
    elif brand_value is not None:
        is_brand_provided = True
    
    car_type_for_query: Optional[str] = None
    is_car_type_provided = False
    if isinstance(car_type_value, str) and car_type_value.strip():
        is_car_type_provided = True
        if not is_all_types_choice(car_type_value):
            car_type_for_query = car_type_value
    elif car_type_value is not None:
        is_car_type_provided = True
    
    budget = None
    if "budget" in extracted_data and extracted_data.get("budget"):
        budget = normalize_budget(extracted_data.get("budget"))
    elif "budget" in update_state:
        budget = normalize_budget(update_state.get("budget"))
    else:
        budget = normalize_budget(state.data.get("budget"))
    
    is_budget_valid = is_budget_value_valid(budget)
    
    missing_criteria = []
    if not is_budget_valid:
        missing_criteria.append("budget")
    if not is_brand_provided:
        missing_criteria.append("brand")
    if not is_car_type_provided:
        missing_criteria.append("car type")
    
    if missing_criteria:
        if update_state:
            updates_to_apply = {}
            for k, v in update_state.items():
                if k == "budget" and not is_budget_valid:
                    continue
                updates_to_apply[k] = v
            if updates_to_apply:
                conversation_manager.update_data(user_id, **updates_to_apply)
        
        if ai_response:
            response_lower = ai_response.lower()
            mentions_missing = any(criterion in response_lower for criterion in missing_criteria)
            if mentions_missing:
                return ai_response
        
        if len(missing_criteria) == 1:
            criterion = missing_criteria[0]
            if criterion == "budget":
                budget_intent = state.data.get("budget_intent") if state and state.data else None
                if isinstance(budget_intent, dict):
                    status = budget_intent.get("status")
                    if status == "too_low":
                        amount_value = budget_intent.get("normalized_value")
                        amount_text = (
                            format_rupees(amount_value)
                            if isinstance(amount_value, (int, float))
                            else str(budget_intent.get("raw_value", "That amount"))
                        )
                        return (
                            f"{amount_text} is too low to find available cars. "
                            "Could you share your budget in lakhs instead? "
                            "For example: '8 lakh', '10 lakh', or '12 lakh'."
                        )
                    if status == "invalid_format":
                        return (
                            "I couldn't quite understand that budget amount. "
                            "Please share it in lakhs (e.g., '8 lakh', '10 lakh')."
                        )
                return _build_dynamic_budget_question(state)
            if criterion == "brand":
                return _build_dynamic_brand_question(state, available_brands)
            if criterion == "car type":
                return _build_dynamic_car_type_question(state, available_types)
        else:
            criteria_list = ", ".join(missing_criteria)
            return f"I still need a few more details: {criteria_list}. Could you please provide them?"
    
    min_price = None
    max_price = budget
    
    try:
        total_count = await car_db.count_cars(
            brand=brand_for_query,
            car_type=car_type_for_query,
            min_price=min_price,
            max_price=max_price
        )
        
        cars = await car_db.search_cars(
            brand=brand_for_query,
            car_type=car_type_for_query,
            min_price=min_price,
            max_price=max_price,
            limit=10
        )
        
        if not cars:
            update_payload = dict(update_state or {})
            update_payload["search_needs_adjustment"] = True
            update_payload["cars"] = []
            conversation_manager.update_data(user_id, **update_payload)
            conversation_manager.update_state(user_id, step="collecting_criteria")
            return ai_response if ai_response else (
                "No car available for these criteria right now. Please change the criteria and try again."
            )
        
        conversation_manager.update_data(
            user_id,
            cars=[c.to_dict() for c in cars],
            total_count=total_count,
            search_needs_adjustment=False,
            **update_state
        )
        conversation_manager.update_state(user_id, step="showing_cars")
        
        return format_car_list(cars, total_count)
        
    except Exception as e:
        print(f"Error searching cars: {e}")
        return f"I encountered an issue searching for cars. Please try again later. Error: {str(e)}"


def _normalize_text(value: Optional[str]) -> str:
    return str(value or "").strip().lower()


def _contains_letter(value: Any) -> bool:
    """Return True if the provided value has at least one alphabetic character."""
    if value is None:
        return False
    if not isinstance(value, str):
        value = str(value)
    return any(ch.isalpha() for ch in value)


def _should_store_new_name(candidate: Any, existing_name: Optional[str]) -> bool:
    """Return True if candidate should replace the stored name."""
    if candidate is None:
        return False
    if existing_name and _contains_letter(existing_name):
        return False  # Never overwrite a valid stored name
    if not _contains_letter(candidate):
        return False  # Ignore numeric or invalid candidates
    return True


def _is_affirmative_response(text: str) -> bool:
    """Return True if text indicates positive confirmation."""
    positives = ["yes", "yep", "yeah", "sure", "ok", "okay", "confirm", "proceed", "go ahead", "please do"]
    return any(word in text for word in positives)


def _is_negative_response(text: str) -> bool:
    """Return True if text indicates rejection."""
    negatives = ["no", "nope", "nah", "don't", "do not", "stop", "cancel", "maybe later", "not now"]
    return any(word in text for word in negatives)


def is_all_brands_choice(value: Optional[str]) -> bool:
    return _normalize_text(value) in ALL_BRAND_KEYWORDS or _normalize_text(value) == _normalize_text(STANDARD_ALL_BRANDS_LABEL)


def is_all_types_choice(value: Optional[str]) -> bool:
    return _normalize_text(value) in ALL_TYPE_KEYWORDS or _normalize_text(value) == _normalize_text(STANDARD_ALL_TYPES_LABEL)


def message_indicates_all_brands(message: str) -> bool:
    msg_lower = message.lower()
    return any(keyword in msg_lower for keyword in ALL_BRAND_KEYWORDS)


def message_indicates_all_types(message: str) -> bool:
    msg_lower = message.lower()
    return any(keyword in msg_lower for keyword in ALL_TYPE_KEYWORDS)


def _match_option_from_list(value: str, options: Optional[List[str]]) -> Optional[str]:
    """Return canonical option text if value exists in provided list."""
    if not isinstance(value, str):
        return None
    normalized_value = _normalize_text(value)
    if not normalized_value or not options:
        return None
    for option in options:
        if isinstance(option, str) and _normalize_text(option) == normalized_value:
            return option
    return None


def _format_available_options_list(options: Optional[List[str]]) -> str:
    """Build a condensed, comma-separated preview of available options."""
    if not options:
        return ""
    seen_normalized = set()
    filtered_options: List[str] = []
    for option in options:
        if not isinstance(option, str):
            continue
        normalized = _normalize_text(option)
        if not normalized or normalized in seen_normalized:
            continue
        seen_normalized.add(normalized)
        filtered_options.append(option.strip())
    if not filtered_options:
        return ""
    max_items = 10
    preview = ", ".join(filtered_options[:max_items])
    if len(filtered_options) > max_items:
        preview += ", ..."
    return preview


def _join_with_and(items: List[str]) -> str:
    """Return human friendly joined string like 'A, B and C'."""
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + f" and {items[-1]}"


def _describe_focus(brand: Optional[str], car_type: Optional[str]) -> str:
    """Describe the current focus selection for prompts."""
    brand_valid = brand and not is_all_brands_choice(brand)
    type_valid = car_type and not is_all_types_choice(car_type)
    if brand_valid and type_valid:
        return f"{brand} {car_type} cars"
    if brand_valid:
        return f"{brand} cars"
    if type_valid:
        return f"{car_type} cars"
    return ""


def _build_dynamic_budget_question(state: Optional["ConversationState"]) -> str:
    """Return contextual budget question text."""
    data = state.data if state and state.data else {}
    brand = data.get("brand")
    car_type = data.get("car_type")
    focus = _describe_focus(brand, car_type)
    if focus:
        intro = f"Great! To surface the best {focus}, I just need your budget."
    else:
        intro = "To show you the best matches, I just need to know your budget."
    return (
        f"{intro}\n\n"
        "Please share it in lakhs (e.g., '8 lakh', '10 lakh')."
    )


def _build_dynamic_brand_question(
    state: Optional["ConversationState"],
    available_brands: Optional[List[str]]
) -> str:
    """Return contextual brand question text."""
    data = state.data if state and state.data else {}
    car_type = data.get("car_type")
    budget = data.get("budget")
    details: List[str] = []
    if car_type and not is_all_types_choice(car_type):
        details.append(f"{car_type} cars")
    if is_budget_value_valid(budget):
        details.append(f"a budget of {format_rupees(budget)}")
    detail_text = ""
    if details:
        detail_text = f"I'm already considering {_join_with_and(details)}.\n"
    preview = _format_available_options_list(available_brands)
    suggestion = (
        f"\n\nHere are a few available brands: {preview}. "
        "You can also say 'all brands' if you're flexible."
        if preview
        else "\n\nYou can also say 'all brands' if you're flexible."
    )
    return f"{detail_text}Which brand should I focus on for you?{suggestion}"


def _build_dynamic_car_type_question(
    state: Optional["ConversationState"],
    available_types: Optional[List[str]]
) -> str:
    """Return contextual car-type question text."""
    data = state.data if state and state.data else {}
    brand = data.get("brand")
    budget = data.get("budget")
    details: List[str] = []
    if brand and not is_all_brands_choice(brand):
        details.append(f"{brand}")
    if is_budget_value_valid(budget):
        details.append(f"a budget of {format_rupees(budget)}")
    detail_text = ""
    if details:
        detail_text = f"I'm lining up options for {_join_with_and(details)}.\n"
    preview = _format_available_options_list(available_types)
    suggestion = (
        f"\n\nAvailable body styles include: {preview}. "
        "You can also say 'all types' to keep it broad."
        if preview
        else "\n\nYou can also say 'all types' to keep it broad."
    )
    return f"{detail_text}What type of car would you like me to focus on?{suggestion}"


def _validate_brand_choice(value: Any, available_brands: Optional[List[str]]):
    """Validate that the provided brand exists in the database."""
    if not isinstance(value, str) or not value.strip():
        return True, value, None
    if is_all_brands_choice(value):
        return True, STANDARD_ALL_BRANDS_LABEL, None
    if not available_brands:
        return True, value.strip(), None  # Can't validate without data
    match = _match_option_from_list(value, available_brands)
    if match:
        return True, match, None
    preview = _format_available_options_list(available_brands)
    if preview:
        message = (
            f"Sorry, we currently don't have cars from '{value.strip()}'. "
            f"Available brands include: {preview}. Could you pick one of these?"
        )
    else:
        message = (
            f"Sorry, we couldn't verify the brand '{value.strip()}' in our inventory right now. "
            "Could you try a different brand?"
        )
    return False, None, message


def _validate_car_type_choice(value: Any, available_types: Optional[List[str]]):
    """Validate that the provided car type exists in the database."""
    if not isinstance(value, str) or not value.strip():
        return True, value, None
    if is_all_types_choice(value):
        return True, STANDARD_ALL_TYPES_LABEL, None
    if not available_types:
        return True, value.strip(), None  # Can't validate without data
    match = _match_option_from_list(value, available_types)
    if match:
        return True, match, None
    preview = _format_available_options_list(available_types)
    if preview:
        message = (
            f"Sorry, we currently don't have car type '{value.strip()}'. "
            f"Available car types include: {preview}. Could you pick one of these?"
        )
    else:
        message = (
            f"Sorry, we couldn't verify the car type '{value.strip()}' in our inventory right now. "
            "Could you try a different type?"
        )
    return False, None, message


def sanitize_brand_type_fields(
    payload: Optional[Dict[str, Any]],
    available_brands: Optional[List[str]],
    available_types: Optional[List[str]],
) -> Tuple[Dict[str, Any], List[str]]:
    """Normalize and validate brand/type entries, returning error messages if any."""
    if not payload:
        return {}, []
    sanitized = dict(payload)
    errors: List[str] = []
    
    if "brand" in sanitized:
        is_valid, normalized_value, error_message = _validate_brand_choice(
            sanitized.get("brand"), available_brands
        )
        if not is_valid:
            errors.append(error_message)
            sanitized.pop("brand", None)
        else:
            sanitized["brand"] = normalized_value
    
    if "car_type" in sanitized:
        is_valid, normalized_value, error_message = _validate_car_type_choice(
            sanitized.get("car_type"), available_types
        )
        if not is_valid:
            errors.append(error_message)
            sanitized.pop("car_type", None)
        else:
            sanitized["car_type"] = normalized_value
    
    return sanitized, errors


def detect_use_case_suggestion(message: str) -> Optional[Dict[str, Any]]:
    """Return the first matching use-case suggestion config for the message."""
    message_lower = message.lower()
    for config in USE_CASE_SUGGESTIONS:
        if any(keyword in message_lower for keyword in config["keywords"]):
            return config
    return None


def _build_car_display_name(car: Dict[str, Any]) -> str:
    """Return a friendly car display name."""
    parts = [
        car.get("brand"),
        car.get("model"),
        car.get("variant"),
    ]
    parts = [part for part in parts if part]
    name = " ".join(parts) if parts else "This car"
    if car.get("year"):
        name = f"{name} ({car['year']})"
    return name


def _format_engine_details(car: Dict[str, Any]) -> Optional[str]:
    engine_parts = []
    if car.get("engine_cc"):
        engine_parts.append(f"{int(car['engine_cc'])}cc")
    if car.get("power_bhp"):
        engine_parts.append(f"{int(car['power_bhp'])} bhp")
    if car.get("fuel_type"):
        engine_parts.append(f"{car['fuel_type']} fuel")
    if not engine_parts:
        return None
    return ", ".join(engine_parts)


def _format_transmission_details(car: Dict[str, Any]) -> Optional[str]:
    if car.get("transmission"):
        return car["transmission"]
    return None


def _format_efficiency_details(car: Dict[str, Any]) -> Optional[str]:
    efficiency_bits = []
    if car.get("mileage"):
        efficiency_bits.append(f"Odometer: {car['mileage']:,} km run")
    if car.get("fuel_type"):
        efficiency_bits.append(f"Fuel type: {car['fuel_type']}")
    return ", ".join(efficiency_bits) if efficiency_bits else None


def build_feature_response(
    message: str,
    cars_data: Optional[List[Dict[str, Any]]],
    selected_car: Optional[Dict[str, Any]],
) -> Optional[str]:
    """Generate a user-facing answer about features from available car data."""
    cars_data = cars_data or []
    message_lower = message.lower()
    asks_features = any(keyword in message_lower for keyword in ["feature", "spec", "detail"])
    asks_engine = "engine" in message_lower
    asks_transmission = "transmission" in message_lower or "gearbox" in message_lower
    asks_mileage = "mileage" in message_lower or "fuel efficiency" in message_lower or "fuel economy" in message_lower
    asks_generic = asks_features or asks_engine or asks_transmission or asks_mileage

    if not asks_generic:
        return None

    # Prefer the selected car, otherwise summarize up to first 3 shown cars
    # NOTE: Display limit of 3 cars for feature responses is also documented in system prompts
    if selected_car:
        target_cars = [selected_car]
    else:
        target_cars = cars_data[:3]

    if not target_cars:
        return (
            "I pulled up our database but I need to know which car to focus on before sharing engine, "
            "transmission, or mileage details. Could you tell me the brand, car type, and your budget so I can bring up the right cars?"
        )

    blocks = []
    for car in target_cars:
        car_lines = []
        engine_details = _format_engine_details(car) if asks_engine or asks_features else None
        transmission_details = _format_transmission_details(car) if asks_transmission or asks_features else None
        efficiency_details = _format_efficiency_details(car) if asks_mileage or asks_features else None

        if engine_details:
            car_lines.append(f"• Engine: {engine_details}")
        elif asks_engine:
            car_lines.append("• Engine: Not listed for this car in our database yet.")

        if transmission_details:
            car_lines.append(f"• Transmission: {transmission_details}")
        elif asks_transmission:
            car_lines.append("• Transmission: Not specified for this car yet.")

        if efficiency_details:
            car_lines.append(f"• Running info: {efficiency_details}")
        elif asks_mileage:
            car_lines.append("• Fuel efficiency: We don't have official mileage numbers recorded for this one.")

        if not car_lines and asks_features:
            car_lines.append("• I don't have detailed specs recorded for this car yet, but I can check other options if you'd like.")

        if car_lines:
            car_title = _build_car_display_name(car)
            block = f"*{car_title}*\n" + "\n".join(f"   {line}" for line in car_lines)
            blocks.append(block)

    if not blocks:
        return (
            "I checked the current cars in our system, but none of them have the specific details you asked for. "
            "Would you like me to pull up a different set of cars or focus on a particular brand?"
        )

    intro = "Here's what I have on these cars right now:"
    if selected_car:
        intro = "Here are the specs I have for the car you selected:"

    return f"{intro}\n\n" + "\n\n".join(blocks)


async def handle_browse_car_flow(
    user_id: str = "default_user",
    message: str = "",
    intent_result: Any = None,
) -> str:
    """Handle the browse used car flow using AI-driven system prompts.
    
    This function relies on Gemini to understand context and make decisions
    about what action to take, rather than using manual if/else logic.
    """
    state = conversation_manager.get_state(user_id)
    print(f"🔵 [browse_car_flow] Incoming message: '{message}'")
    
    # Check for exit/back to main menu (whole word match only)
    # Use word boundaries to avoid false matches (e.g., "back" in "Hatchback")
    message_lower = message.lower().strip()
    exit_keywords = ["back", "menu", "main menu", "exit", "cancel", "quit", "stop", "done"]
    exit_pattern = r'\b(?:' + '|'.join(re.escape(kw) for kw in exit_keywords) + r')\b'
    if re.search(exit_pattern, message_lower):
        print(f"🔵 [browse_car_flow] Exit keyword detected in message: '{message}'")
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
    print(f"🔵 [browse_car_flow] Processing message in browse_car flow: '{message}'")
    
    # Get available brands and types from database
    available_brands = await get_brands_from_db()
    available_types = await get_car_types_from_db()
    
    # Initialize flow if not already started
    # If switching from another flow, clear old state first
    if state is None or state.flow_name != "browse_car":
        if state is not None and state.flow_name != "browse_car":
            print(f"🔄 [browse_car_flow] Switching from {state.flow_name} to browse_car - clearing old state")
            conversation_manager.clear_state(user_id)
        # Create fresh state for browse_car flow
        conversation_manager.set_state(
            user_id,
            ConversationState(
                user_id=user_id,
                flow_name="browse_car",
                step="collecting_criteria",
                data={}  # Ensure fresh empty data dictionary
            )
        )
    state = conversation_manager.get_state(user_id)
    print(f"🔵 [browse_car_flow] State after init: flow={state.flow_name if state else 'None'}, step={state.step if state else 'None'}, data_keys={list(state.data.keys()) if state and state.data else []}")

    # Handle pending flow switch confirmations (e.g., switching to About Us)
    pending_switch = state.pending_flow_switch if state else None
    if pending_switch:
        if _is_affirmative_response(message_lower):
            target_flow = pending_switch.get("target_flow")
            original_message = pending_switch.get("target_message") or message
            conversation_manager.update_state(user_id, pending_flow_switch=None)
            if target_flow == "about_us":
                conversation_manager.clear_state(user_id)
                from about_us_flow import handle_about_us_flow
                return await handle_about_us_flow(user_id, original_message, None)
        elif _is_negative_response(message_lower):
            decline_response = pending_switch.get("decline_response") or "No problem! We'll continue with your current request."
            conversation_manager.update_state(user_id, pending_flow_switch=None)
            return decline_response
        else:
            return pending_switch.get("confirmation_message") or "Would you like to switch topics?"
    
    # Use AI to process the message and make decisions
    try:
        # Get current cars list if in showing_cars step
        available_cars = None
        if state.step == "showing_cars" and state.data.get("cars"):
            available_cars = state.data.get("cars")
        
        # Process message using AI system prompts
        ai_result = await process_browse_car_message(
                message=message,
                conversation_context={
                    "step": state.step,
                    "data": state.data
                },
                available_brands=available_brands,
                available_types=available_types,
            available_cars=available_cars,
        )
        
        action = ai_result.get("action")
        extracted_data = ai_result.get("extracted_data", {})
        next_step = ai_result.get("next_step")
        update_state = ai_result.get("update_state", {})
        ai_response = ai_result.get("response", "")
        potential_switch = ai_result.get("potential_flow_switch")
        
        update_state, availability_errors = sanitize_brand_type_fields(
            update_state, available_brands, available_types
        )
        if availability_errors:
            if update_state:
                conversation_manager.update_data(user_id, **update_state)
            return "\n\n".join(availability_errors)
        
        print(f"🤖 [browse_car_flow] AI Decision - Action: {action}, Next Step: {next_step}")
        print(f"🤖 [browse_car_flow] Reasoning: {ai_result.get('reasoning', 'N/A')}")

        # Gracefully exit test drive flow if user requests it
        if action == "change_criteria" and state.step and state.step.startswith("test_drive_"):
            _reset_test_drive_data(user_id)
            conversation_manager.update_state(user_id, step="collecting_criteria")
            return ai_response if ai_response else (
                "Sure, we can pause the test drive for now. What would you like to do next?"
            )

        if potential_switch and potential_switch.get("target_flow"):
            confirmation_msg = potential_switch.get("confirmation_message") or ai_response or (
                "Would you like me to switch topics?"
            )
            conversation_manager.update_state(
                user_id,
                pending_flow_switch={
                    "target_flow": potential_switch.get("target_flow"),
                    "target_message": potential_switch.get("target_message") or message,
                    "confirmation_message": confirmation_msg,
                    "decline_response": potential_switch.get("decline_response")
                    or "No worries! We'll stay on the current topic.",
                },
            )
            return confirmation_msg
        
        # Execute action based on AI's decision
        if action == "search_cars":
            return await _run_car_search(
                user_id=user_id,
                update_state=update_state,
                extracted_data=extracted_data,
                ai_response=ai_response,
                available_brands=available_brands,
                available_types=available_types,
            )
    
        elif action == "answer_question":
            cars_data = state.data.get("cars", [])
            selected_car = state.data.get("selected_car")
            feature_response = build_feature_response(message, cars_data, selected_car)
            if feature_response:
                return feature_response
            return ai_response if ai_response else "I'm here to help! Could you let me know which car you want details about?"

        elif action == "select_car":
            # AI determined user selected a car
            car_number = extracted_data.get("car_number")
            cars_data = state.data.get("cars", [])
            
            if car_number and 1 <= car_number <= len(cars_data):
                selected_car = cars_data[car_number - 1]
                conversation_manager.update_data(user_id, selected_car=selected_car)
                
                # Automatically start test drive booking flow after car selection
                conversation_manager.update_data(
                    user_id,
                    test_drive_name=None,
                    test_drive_phone=None,
                    test_drive_has_dl=None,
                    test_drive_location=None,
                    test_drive_home_address=None,
                    test_drive_date=None,
                    test_drive_time=None,
                )
                conversation_manager.update_state(user_id, step="test_drive_name")
                
                year_str = f"({selected_car.get('year')})" if selected_car.get('year') else ""
                variant_str = f" {selected_car.get('variant')}" if selected_car.get('variant') else ""
                
                return ai_response if ai_response else (
                    f"Excellent choice! You've selected the *{selected_car.get('brand')} {selected_car.get('model')}{variant_str} {year_str}* 🎉\n\n"
                    "Let's get your test drive booked! 🚗💨\n\n"
                    "To get started, could you please share your name?"
                )
            else:
                return ai_response if ai_response else (
                    f"Please select a number between 1 and {len(cars_data)}. "
                    "Or type 'change' to modify your search criteria."
                )
        
        elif action == "book_test_drive":
            # AI determined user wants to book test drive
            conversation_manager.update_data(
                user_id,
                test_drive_name=None,
                test_drive_phone=None,
                test_drive_has_dl=None,
                test_drive_location=None,
                test_drive_home_address=None,
                test_drive_date=None,
                test_drive_time=None,
            )
            conversation_manager.update_state(user_id, step="test_drive_name")
            return ai_response if ai_response else (
                "Perfect! Let's get your test drive booked! 🚗💨\n\n"
                "To get started, could you please share your name?"
            )
        
        elif action == "calculate_emi":
            # AI determined user wants to calculate EMI - check if confirmation needed
            needs_confirmation = ai_result.get("needs_confirmation", False)
            pending_switch = state.pending_flow_switch
            
            # Check if we're waiting for confirmation
            if pending_switch and pending_switch.get("target_flow") == "emi":
                # User is responding to confirmation
                message_lower = message.lower().strip()
                if any(word in message_lower for word in ["yes", "yep", "yeah", "sure", "ok", "okay", "confirm", "proceed"]):
                    # User confirmed - proceed with switch
                    selected_car = state.data.get("selected_car")
                    conversation_manager.clear_state(user_id)
                    
                    from emi_flow import handle_emi_flow
                    conversation_manager.set_state(
                        user_id,
                        ConversationState(
                            user_id=user_id,
                            flow_name="emi",
                            step="down_payment",
                            data={"selected_car": selected_car, "down_payment": None, "tenure": None},
                            pending_flow_switch=None
                        )
                    )
                    return await handle_emi_flow(user_id, message, None)
                elif any(word in message_lower for word in ["no", "nope", "cancel", "back", "stay"]):
                    # User declined - clear pending switch and continue in current flow
                    conversation_manager.update_state(user_id, pending_flow_switch=None)
                    return "No problem! We'll stay here. What would you like to do with the selected car?\n\n1️⃣ Book a test drive\n2️⃣ Calculate EMI\n3️⃣ Change search criteria"
                else:
                    # Unclear response - ask again
                    return pending_switch.get("confirmation_message", "Would you like to calculate EMI for this car? (Yes/No)")
            
            # Check if confirmation is needed
            if needs_confirmation:
                # Store pending switch and ask for confirmation
                confirmation_msg = ai_result.get("confirmation_message") or (
                    f"I see you mentioned EMI. Would you like to calculate the EMI for the {state.data.get('selected_car', {}).get('brand', 'selected')} {state.data.get('selected_car', {}).get('model', 'car')}?\n\n"
                    "Please reply with 'Yes' to proceed with EMI calculation, or 'No' to stay here."
                )
                conversation_manager.update_state(
                    user_id,
                    pending_flow_switch={
                        "target_flow": "emi",
                        "target_message": message,
                        "confirmation_message": confirmation_msg
                    }
                )
                return confirmation_msg
            
            # No confirmation needed - proceed with switch
            selected_car = state.data.get("selected_car")
            conversation_manager.clear_state(user_id)
            
            from emi_flow import handle_emi_flow
            conversation_manager.set_state(
                user_id,
                ConversationState(
                    user_id=user_id,
                    flow_name="emi",
                    step="down_payment",
                    data={"selected_car": selected_car, "down_payment": None, "tenure": None},
                    pending_flow_switch=None
                )
            )
            return await handle_emi_flow(user_id, message, None)
        
        elif action == "change_criteria" or action == "reset_criteria":
            # AI determined user wants to change/reset criteria
            conversation_manager.update_state(user_id, step="collecting_criteria")
            conversation_manager.update_data(
                user_id,
                brand=None,
                budget=None,
                car_type=None,
                cars=None,
                selected_car=None,
                test_drive_name=None,
                test_drive_phone=None,
                test_drive_has_dl=None,
                test_drive_location=None,
                test_drive_home_address=None,
                test_drive_date=None,
                test_drive_time=None,
                search_needs_adjustment=False
            )
            return ai_response if ai_response else (
                "No problem! Let's start fresh. 🔄\n\n"
                "What would you like to search for?"
            )
        
        elif action == "collect_info" or action.startswith("store_") or action == "confirm_test_drive":
            # Check if we're in test drive collection or search criteria collection
            current_step = state.step
            
            # If we're NOT in test drive steps, handle regular search criteria collection
            if not (current_step.startswith("test_drive_") or current_step in ["ask_for_dl", "ask_for_location", "ask_for_license", "confirm_test_drive"]):
                # Regular search criteria collection
                # Build comprehensive updates from both update_state and extracted_data
                all_updates: Dict[str, Any] = {}
                use_case_suggestion = detect_use_case_suggestion(message)
                use_case_text_to_append: Optional[str] = None
                previous_use_case_hint = state.data.get("last_use_case_hint") if state and state.data else None
                existing_budget_value = state.data.get("budget") if state and state.data else None
                existing_budget_valid = is_budget_value_valid(existing_budget_value)
                invalid_rupee_amount = _detect_small_rupee_amount(message)
                
                def apply_budget_candidate(candidate_value: Any, source_label: str) -> None:
                    """Store valid budgets or capture invalid intents for future messaging."""
                    nonlocal existing_budget_valid
                    if candidate_value is None:
                        return
                    
                    if invalid_rupee_amount is not None and "budget_intent" not in all_updates:
                        all_updates["budget_intent"] = {
                            "status": "too_low",
                            "source": f"{source_label}_rupees",
                            "normalized_value": invalid_rupee_amount,
                            "raw_value": invalid_rupee_amount,
                        }
                        existing_budget_valid = False
                        print(f"⚠️ [browse_car_flow] Detected rupee amount below threshold: {invalid_rupee_amount}")
                        return
                    
                    normalized_value = normalize_budget(candidate_value)
                    if normalized_value is not None and normalized_value >= MIN_REASONABLE_BUDGET_RUPEES:
                        all_updates["budget"] = normalized_value
                        all_updates["budget_intent"] = None
                        existing_budget_valid = True
                        print(f"💰 [browse_car_flow] Budget extracted and normalized: {normalized_value} (source={source_label})")
                        return
                    
                    # If a valid budget already exists, do not override it with invalid input
                    if existing_budget_valid or "budget" in all_updates:
                        print(f"⚠️ [browse_car_flow] Ignoring invalid budget from {source_label} because a valid budget already exists.")
                        return
                    
                    intent_status = "too_low" if normalized_value is not None else "invalid_format"
                    intent_payload: Dict[str, Any] = {
                        "status": intent_status,
                        "source": source_label,
                    }
                    if normalized_value is not None:
                        intent_payload["normalized_value"] = normalized_value
                    if isinstance(candidate_value, (int, float)):
                        intent_payload["raw_value"] = float(candidate_value)
                    else:
                        intent_payload["raw_value"] = str(candidate_value)
                    
                    all_updates["budget_intent"] = intent_payload
                    print(f"⚠️ [browse_car_flow] Captured unresolved budget intent: {intent_payload}")
                
                # First, add update_state data
                if update_state:
                    for key, value in update_state.items():
                        if key == "budget":
                            apply_budget_candidate(value, "update_state")
                        elif key == "budget_intent":
                            # Always derive this ourselves to avoid stale data
                            continue
                        else:
                            all_updates[key] = value
                
                # Then, check extracted_data for budget (in case AI extracted it but didn't put it in update_state)
                if extracted_data:
                    # Extract budget if present in extracted_data
                    if "budget" in extracted_data:
                        apply_budget_candidate(extracted_data.get("budget"), "extracted_data")
                    
                    # Also extract brand and car_type if present
                    if extracted_data.get("brand"):
                        all_updates["brand"] = extracted_data.get("brand")
                    if extracted_data.get("car_type"):
                        all_updates["car_type"] = extracted_data.get("car_type")

                if use_case_suggestion:
                    suggestion_id = use_case_suggestion.get("id")
                    if suggestion_id and suggestion_id != previous_use_case_hint:
                        all_updates["last_use_case_hint"] = suggestion_id
                        if use_case_suggestion.get("text"):
                            use_case_text_to_append = use_case_suggestion["text"]
                    if (
                        use_case_suggestion.get("car_type")
                        and not all_updates.get("car_type")
                        and not state.data.get("car_type")
                    ):
                        all_updates["car_type"] = use_case_suggestion["car_type"]

                # Detect explicit "all brands"/"all types" intents even if AI missed them
                if not all_updates.get("brand") and not state.data.get("brand") and message_indicates_all_brands(message):
                    all_updates["brand"] = STANDARD_ALL_BRANDS_LABEL
                if not all_updates.get("car_type") and not state.data.get("car_type") and message_indicates_all_types(message):
                    all_updates["car_type"] = STANDARD_ALL_TYPES_LABEL
                
                # Update state with all collected data
                all_updates, availability_errors_collect = sanitize_brand_type_fields(
                    all_updates, available_brands, available_types
                )
                if availability_errors_collect:
                    if all_updates:
                        conversation_manager.update_data(user_id, **all_updates)
                    return "\n\n".join(availability_errors_collect)
                if all_updates:
                    if any(field in all_updates for field in ("brand", "car_type", "budget")):
                        all_updates["search_needs_adjustment"] = False
                    conversation_manager.update_data(user_id, **all_updates)
                    # Refresh state after update
                    state = conversation_manager.get_state(user_id)
                    print(f"💰 [browse_car_flow] Updated state with: {list(all_updates.keys())}")
                    if "budget" in all_updates:
                        print(f"💰 [browse_car_flow] Budget stored: {all_updates['budget']}")
                
                # Refresh state to get latest data
                state = conversation_manager.get_state(user_id)
                
                # SAFEGUARD: Check if budget already exists and is valid, but AI is asking for it
                existing_budget = state.data.get("budget")
                budget_is_valid = is_budget_value_valid(existing_budget)
                
                # If budget is valid but AI response is asking for budget, override it
                if budget_is_valid and ai_response:
                    response_lower = ai_response.lower()
                    budget_keywords = ["budget", "price", "cost", "lakh", "rupee"]
                    if any(keyword in response_lower for keyword in budget_keywords) and ("what" in response_lower or "?" in response_lower):
                        # AI is asking for budget but it already exists - ask for what's actually missing
                        existing_brand = state.data.get("brand")
                        existing_type = state.data.get("car_type")
                        
                        # Check if brand/type are actually valid (not "All brands"/"All types")
                        has_valid_brand = existing_brand and not is_all_brands_choice(existing_brand)
                        has_valid_type = existing_type and not is_all_types_choice(existing_type)
                        
                        if not has_valid_brand and not has_valid_type:
                            brand_prompt = _build_dynamic_brand_question(state, available_brands)
                            type_prompt = _build_dynamic_car_type_question(state, available_types)
                            ai_response = f"{brand_prompt}\n\n{type_prompt}"
                        elif not has_valid_brand:
                            ai_response = _build_dynamic_brand_question(state, available_brands)
                        elif not has_valid_type:
                            ai_response = _build_dynamic_car_type_question(state, available_types)
                        else:
                            # Everything is collected, should search
                            ai_response = "Perfect! I have all the information. Let me search for cars matching your criteria..."
                
                # Update step if AI specified next step
                if next_step and next_step != state.step:
                    conversation_manager.update_state(user_id, step=next_step)
                
                if use_case_text_to_append:
                    if ai_response:
                        ai_response = f"{ai_response}\n\n{use_case_text_to_append}"
                    else:
                        ai_response = use_case_text_to_append
                
                refreshed_state = conversation_manager.get_state(user_id)
                if (
                    refreshed_state
                    and refreshed_state.step == "collecting_criteria"
                    and not refreshed_state.data.get("search_needs_adjustment")
                    and _has_complete_search_criteria(refreshed_state.data)
                ):
                    print("🔎 [browse_car_flow] All criteria collected but AI did not trigger search. Running search automatically.")
                    return await _run_car_search(
                        user_id=user_id,
                        update_state={},
                        extracted_data={},
                        ai_response=None,
                        available_brands=available_brands,
                        available_types=available_types,
                    )
                
                # Return AI-generated response (potentially overridden by safeguard)
                return ai_response if ai_response else (
                    "I'd be happy to help! Could you provide more details?"
                )
            
            # If we're in test drive steps, handle test drive information collection
            if current_step.startswith("test_drive_") or current_step in ["ask_for_dl", "ask_for_location", "ask_for_license", "confirm_test_drive"]:
                # Handle test drive information collection
                # Get current state data first
                current_data = conversation_manager.get_state(user_id).data
                
                # Build comprehensive updates from both update_state and extracted_data
                # Only update fields that have actual values (not None) to preserve existing data
                all_updates = {}
                phone_errors: List[str] = []
                name_errors: List[str] = []
                
                # First, process update_state (from AI's update_state field)
                if update_state:
                    existing_name = current_data.get("test_drive_name")
                    for key, value in update_state.items():
                        if key == "test_drive_phone":
                            normalized_phone, error_message = normalize_indian_phone_number(value)
                            if normalized_phone:
                                all_updates["test_drive_phone"] = normalized_phone
                            elif error_message:
                                phone_errors.append(error_message)
                        elif key == "test_drive_name":
                            if not _should_store_new_name(value, existing_name):
                                continue
                            normalized_name, error_message = normalize_name(value)
                            if normalized_name:
                                all_updates["test_drive_name"] = normalized_name
                                existing_name = normalized_name
                            elif error_message:
                                name_errors.append(error_message)
                        elif key.startswith("test_drive_") and value is not None:
                            all_updates[key] = value
                
                # Then, process extracted_data (from AI's extracted_data field)
                if extracted_data:
                    existing_name = current_data.get("test_drive_name")
                    # Map extracted_data fields to state keys
                    if extracted_data.get("name") and _should_store_new_name(extracted_data.get("name"), existing_name):
                        name_candidate = extracted_data.get("name")
                        normalized_name, error_message = normalize_name(name_candidate)
                        if normalized_name:
                            all_updates["test_drive_name"] = normalized_name
                            existing_name = normalized_name
                        elif error_message:
                            name_errors.append(error_message)
                    if extracted_data.get("phone") and not current_data.get("test_drive_phone"):
                        normalized_phone, error_message = normalize_indian_phone_number(extracted_data.get("phone"))
                        if normalized_phone:
                            all_updates["test_drive_phone"] = normalized_phone
                        elif error_message:
                            phone_errors.append(error_message)
                    if extracted_data.get("has_dl") is not None and current_data.get("test_drive_has_dl") is None:
                        all_updates["test_drive_has_dl"] = extracted_data.get("has_dl")
                    if extracted_data.get("location") and not current_data.get("test_drive_location"):
                        # Normalize location: "showroom"/"1" -> "showroom", "home"/"pickup"/"2" -> "home"
                        location = extracted_data.get("location")
                        if location:
                            location_lower = str(location).lower().strip()
                            if location_lower in ["showroom", "1", "at showroom", "at our showroom"]:
                                all_updates["test_drive_location"] = "showroom"
                            elif location_lower in ["home", "pickup", "2", "home pickup", "home pickup"]:
                                all_updates["test_drive_location"] = "home"
                            else:
                                all_updates["test_drive_location"] = location
                    date_text = extracted_data.get("preferred_date") or extracted_data.get("date")
                    if date_text and not current_data.get("test_drive_date"):
                        parsed_date = parse_test_drive_date(date_text)
                        if parsed_date:
                            all_updates["test_drive_date"] = parsed_date
                    time_text = extracted_data.get("preferred_time") or extracted_data.get("time") or extracted_data.get("time_slot")
                    if time_text and not current_data.get("test_drive_time"):
                        parsed_time = parse_test_drive_time(time_text)
                        if parsed_time:
                            all_updates["test_drive_time"] = parsed_time
                
                # Apply all updates at once
                if all_updates:
                    conversation_manager.update_data(user_id, **all_updates)
                    # Refresh current_data after update
                    current_data = conversation_manager.get_state(user_id).data
                
                if name_errors and not current_data.get("test_drive_name"):
                    return name_errors[-1]
                
                if phone_errors and not current_data.get("test_drive_phone"):
                    return phone_errors[-1]
                
                # If we're waiting for specific follow-ups, interpret the latest message accordingly
                if current_step == "test_drive_name":
                    # If user already gave a valid name earlier but now sends a phone number, store it.
                    existing_name = current_data.get("test_drive_name")
                    normalized_phone_candidate, _ = normalize_indian_phone_number(message)
                    if (
                        normalized_phone_candidate
                        and existing_name
                        and _contains_letter(existing_name)
                        and not _contains_letter(message)
                    ):
                        conversation_manager.update_data(user_id, test_drive_phone=normalized_phone_candidate)
                        current_data = conversation_manager.get_state(user_id).data
                    else:
                        if not _contains_letter(message):
                            return (
                                "Looks like you shared a number. Could you please share your name "
                                "(for example, 'Neha Rao') so I can finish the booking?"
                            )
                        normalized_name, error_message = normalize_name(message)
                        if normalized_name:
                            conversation_manager.update_data(user_id, test_drive_name=normalized_name)
                            current_data = conversation_manager.get_state(user_id).data
                        else:
                            return error_message or "Please provide a valid name (at least 2 characters)."
                elif current_step == "test_drive_phone":
                    normalized_phone, error_message = normalize_indian_phone_number(message)
                    if normalized_phone:
                        conversation_manager.update_data(user_id, test_drive_phone=normalized_phone)
                        current_data = conversation_manager.get_state(user_id).data
                    else:
                        return error_message or "Please share a 10-digit Indian mobile number (e.g., 9876543210)."
                elif current_step == "test_drive_home_address":
                    address_text = message.strip()
                    if address_text:
                        conversation_manager.update_data(user_id, test_drive_home_address=address_text)
                        current_data = conversation_manager.get_state(user_id).data
                    else:
                        return "Please share the complete pickup address, including landmarks and pincode."
                elif current_step == "test_drive_date":
                    parsed_date = parse_test_drive_date(message)
                    if parsed_date:
                        conversation_manager.update_data(user_id, test_drive_date=parsed_date)
                        current_data = conversation_manager.get_state(user_id).data
                    else:
                        return "Could you confirm the date once more? For example, say 'tomorrow', '25 Jan', or 'next Friday'."
                elif current_step == "test_drive_time":
                    parsed_time = parse_test_drive_time(message)
                    if parsed_time:
                        conversation_manager.update_data(user_id, test_drive_time=parsed_time)
                        current_data = conversation_manager.get_state(user_id).data
                    else:
                        return "What time suits you? You can say '10 am', 'afternoon', or '6:30 pm'."
                
                test_drive_name = current_data.get("test_drive_name")
                test_drive_phone = current_data.get("test_drive_phone")
                test_drive_has_dl = current_data.get("test_drive_has_dl")
                test_drive_location = current_data.get("test_drive_location")
                test_drive_home_address = current_data.get("test_drive_home_address")
                test_drive_date = current_data.get("test_drive_date")
                test_drive_time = current_data.get("test_drive_time")
                selected_car = current_data.get("selected_car")
                
                print(
                    "🔵 [browse_car_flow] Test drive data check - "
                    f"Name: {test_drive_name}, Phone: {test_drive_phone}, "
                    f"DL: {test_drive_has_dl}, Location: {test_drive_location}, "
                    f"Home address: {bool(test_drive_home_address)}, "
                    f"Date: {test_drive_date}, Time: {test_drive_time}"
                )
                
                if test_drive_name and not _contains_letter(test_drive_name):
                    conversation_manager.update_data(user_id, test_drive_name=None)
                    conversation_manager.update_state(user_id, step="test_drive_name")
                    return (
                        "Looks like I saved a number where your name should be. "
                        "Could you share your name (for example, 'Neha Rao') so I can finish the booking?"
                    )
                
                # Check if user just answered DL question in this message
                message_lower = message.lower().strip()
                if test_drive_has_dl is None:
                    if any(word in message_lower for word in ["yes", "yep", "yeah", "sure", "i have", "i do", "yes i have", "yes i do"]):
                        conversation_manager.update_data(user_id, test_drive_has_dl=True)
                        test_drive_has_dl = True
                        # Refresh current_data
                        current_data = conversation_manager.get_state(user_id).data
                    elif any(word in message_lower for word in ["no", "nope", "nah", "i don't", "i don't have", "no i don't", "no i don't have"]):
                        conversation_manager.update_data(user_id, test_drive_has_dl=False)
                        test_drive_has_dl = False
                        # Refresh current_data
                        current_data = conversation_manager.get_state(user_id).data
                
                # Refresh values after potential DL update
                test_drive_name = current_data.get("test_drive_name")
                test_drive_phone = current_data.get("test_drive_phone")
                test_drive_has_dl = current_data.get("test_drive_has_dl")
                test_drive_location = current_data.get("test_drive_location")
                
                # Determine what information is missing and what step to go to next
                # Check in priority order: name -> phone -> DL -> location
                if not test_drive_name:
                    # Need name
                    conversation_manager.update_state(user_id, step="test_drive_name")
                    return (
                        "Perfect! Let's get your test drive booked! 🚗💨\n\n"
                        "To get started, could you please share your name?"
                    )
                elif not test_drive_phone:
                    # Need phone
                    conversation_manager.update_state(user_id, step="test_drive_phone")
                    return (
                        f"Thanks, {test_drive_name}! Could you please share your 10-digit phone number ?"
                    )
                elif test_drive_has_dl is None:
                    # Need driving license info
                    conversation_manager.update_state(user_id, step="test_drive_dl")
                    return ai_response if ai_response else (
                        "Great! Do you have a valid driver's license?"
                    )
                elif not test_drive_location:
                    # Need location
                    conversation_manager.update_state(user_id, step="test_drive_location")
                    return ai_response if ai_response else (
                        "Perfect! Where would you prefer the test drive?\n\n"
                        "1️⃣ At our showroom:\n"
                        f"{SHOWROOM_DETAILS}\n\n"
                        "2️⃣ Home pickup (we'll come to your location)"
                    )
                elif test_drive_location == "home" and not test_drive_home_address:
                    conversation_manager.update_state(user_id, step="test_drive_home_address")
                    return ai_response if ai_response else (
                        "Great! We'll arrange a home pickup. Please share the complete pickup address, "
                        "including landmarks and pincode."
                    )
                elif not test_drive_date:
                    conversation_manager.update_state(user_id, step="test_drive_date")
                    return ai_response if ai_response else (
                        "Noted! When would you like the test drive? You can say things like "
                        "'tomorrow', '25th January', or 'next Friday'."
                    )
                elif not test_drive_time:
                    conversation_manager.update_state(user_id, step="test_drive_time")
                    return ai_response if ai_response else (
                        "Great! What time works best for you? For example, '10 am', 'afternoon', or '6:30 pm'."
                    )
                else:
                    # All information collected - create booking
                    try:
                        pickup_address = test_drive_home_address if test_drive_location == "home" else None
                        location_text = (
                            "at our showroom\n" + SHOWROOM_DETAILS
                            if test_drive_location == "showroom"
                            else f"with home pickup at:\n{pickup_address}"
                        )
                        dl_text = "with your driving license" if test_drive_has_dl else "and bring a valid driving license"
                        year_str = f"({selected_car.get('year')})" if selected_car.get('year') else ""
                        variant_str = f" {selected_car.get('variant')}" if selected_car.get('variant') else ""
                        
                        booking_id = await car_db.create_test_drive_booking(
                            user_name=test_drive_name,
                            phone_number=test_drive_phone,
                            car_id=selected_car["id"],
                            has_dl=test_drive_has_dl,
                            location_type=test_drive_location,
                            pickup_address=pickup_address,
                            preferred_date=test_drive_date,
                            time_slot=test_drive_time
                        )
                        
                        # Clear conversation state
                        conversation_manager.clear_state(user_id)
                        
                        return (
                            f"🎉 *Test Drive Booked Successfully!*\n\n"
                            f"*Car:* {selected_car.get('brand', 'N/A')} {selected_car.get('model', 'N/A')}{variant_str} {year_str}\n"
                            f"*Name:* {test_drive_name}\n"
                            f"*Phone:* {test_drive_phone}\n"
                            f"*Location:* {location_text}\n"
                            f"*Date:* {format_test_drive_date(test_drive_date)}\n"
                            f"*Time:* {test_drive_time}\n"
                            f"*Booking ID:* #{booking_id}\n\n"
                            f"Our team will contact you shortly to confirm the details {dl_text}. "
                            f"We're excited to show you this amazing car! 🚗✨\n\n"
                            f"Is there anything else I can help you with?"
                        )
                    except Exception as e:
                        return f"I encountered an error booking your test drive. Please try again or contact us directly. Error: {str(e)}"
        
        elif action == "validate_and_continue":
            # AI determined we should validate and continue to next step
            # Use the same logic as collect_info for test drive steps
            current_step = state.step
            if current_step.startswith("test_drive_") or current_step in ["ask_for_dl", "ask_for_location", "ask_for_license", "confirm_test_drive"]:
                # Get current state data first
                current_data = conversation_manager.get_state(user_id).data
                
                # Build comprehensive updates from both update_state and extracted_data
                all_updates = {}
                phone_errors: List[str] = []
                name_errors: List[str] = []
                
                # First, process update_state
                if update_state:
                    existing_name = current_data.get("test_drive_name")
                    for key, value in update_state.items():
                        if key == "test_drive_phone":
                            normalized_phone, error_message = normalize_indian_phone_number(value)
                            if normalized_phone:
                                all_updates["test_drive_phone"] = normalized_phone
                            elif error_message:
                                phone_errors.append(error_message)
                        elif key == "test_drive_name":
                            if not _should_store_new_name(value, existing_name):
                                continue
                            normalized_name, error_message = normalize_name(value)
                            if normalized_name:
                                all_updates["test_drive_name"] = normalized_name
                                existing_name = normalized_name
                            elif error_message:
                                name_errors.append(error_message)
                        elif key.startswith("test_drive_") and value is not None:
                            all_updates[key] = value
                
                # Then, process extracted_data
                if extracted_data:
                    existing_name = current_data.get("test_drive_name")
                    if extracted_data.get("name") and _should_store_new_name(extracted_data.get("name"), existing_name):
                        name_candidate = extracted_data.get("name")
                        normalized_name, error_message = normalize_name(name_candidate)
                        if normalized_name:
                            all_updates["test_drive_name"] = normalized_name
                            existing_name = normalized_name
                        elif error_message:
                            name_errors.append(error_message)
                    if extracted_data.get("phone") and not current_data.get("test_drive_phone"):
                        normalized_phone, error_message = normalize_indian_phone_number(extracted_data.get("phone"))
                        if normalized_phone:
                            all_updates["test_drive_phone"] = normalized_phone
                        elif error_message:
                            phone_errors.append(error_message)
                    if extracted_data.get("has_dl") is not None and current_data.get("test_drive_has_dl") is None:
                        all_updates["test_drive_has_dl"] = extracted_data.get("has_dl")
                    if extracted_data.get("location") and not current_data.get("test_drive_location"):
                        location = extracted_data.get("location")
                        if location:
                            location_lower = str(location).lower().strip()
                            if location_lower in ["showroom", "1", "at showroom", "at our showroom"]:
                                all_updates["test_drive_location"] = "showroom"
                            elif location_lower in ["home", "pickup", "2", "home pickup"]:
                                all_updates["test_drive_location"] = "home"
                            else:
                                all_updates["test_drive_location"] = location
                    date_text = extracted_data.get("preferred_date") or extracted_data.get("date")
                    if date_text and not current_data.get("test_drive_date"):
                        parsed_date = parse_test_drive_date(date_text)
                        if parsed_date:
                            all_updates["test_drive_date"] = parsed_date
                    time_text = extracted_data.get("preferred_time") or extracted_data.get("time") or extracted_data.get("time_slot")
                    if time_text and not current_data.get("test_drive_time"):
                        parsed_time = parse_test_drive_time(time_text)
                        if parsed_time:
                            all_updates["test_drive_time"] = parsed_time
                
                # Apply all updates
                if all_updates:
                    conversation_manager.update_data(user_id, **all_updates)
                    current_data = conversation_manager.get_state(user_id).data
                
                if name_errors and not current_data.get("test_drive_name"):
                    return name_errors[-1]
                
                if phone_errors and not current_data.get("test_drive_phone"):
                    return phone_errors[-1]
                
                if current_step == "test_drive_name":
                    existing_name = current_data.get("test_drive_name")
                    normalized_phone_candidate, _ = normalize_indian_phone_number(message)
                    if (
                        normalized_phone_candidate
                        and existing_name
                        and _contains_letter(existing_name)
                        and not _contains_letter(message)
                    ):
                        conversation_manager.update_data(user_id, test_drive_phone=normalized_phone_candidate)
                        current_data = conversation_manager.get_state(user_id).data
                    else:
                        if not _contains_letter(message):
                            return (
                                "Looks like you shared a number. Could you please share your name "
                                "(for example, 'Neha Rao') so I can finish the booking?"
                            )
                        normalized_name, error_message = normalize_name(message)
                        if normalized_name:
                            conversation_manager.update_data(user_id, test_drive_name=normalized_name)
                            current_data = conversation_manager.get_state(user_id).data
                        else:
                            return error_message or "Please provide a valid name (at least 2 characters)."
                elif current_step == "test_drive_phone":
                    normalized_phone, error_message = normalize_indian_phone_number(message)
                    if normalized_phone:
                        conversation_manager.update_data(user_id, test_drive_phone=normalized_phone)
                        current_data = conversation_manager.get_state(user_id).data
                    else:
                        return error_message or "Please share a 10-digit Indian mobile number (e.g., 9876543210)."
                elif current_step == "test_drive_home_address":
                    address_text = message.strip()
                    if address_text:
                        conversation_manager.update_data(user_id, test_drive_home_address=address_text)
                        current_data = conversation_manager.get_state(user_id).data
                
                # Check if user just answered DL question
                message_lower = message.lower().strip()
                if current_data.get("test_drive_has_dl") is None:
                    if any(word in message_lower for word in ["yes", "yep", "yeah", "sure", "i have", "i do", "yes i have", "yes i do"]):
                        conversation_manager.update_data(user_id, test_drive_has_dl=True)
                        current_data = conversation_manager.get_state(user_id).data
                    elif any(word in message_lower for word in ["no", "nope", "nah", "i don't", "i don't have", "no i don't", "no i don't have"]):
                        conversation_manager.update_data(user_id, test_drive_has_dl=False)
                        current_data = conversation_manager.get_state(user_id).data
                
                # Get current values
                test_drive_name = current_data.get("test_drive_name")
                test_drive_phone = current_data.get("test_drive_phone")
                test_drive_has_dl = current_data.get("test_drive_has_dl")
                test_drive_location = current_data.get("test_drive_location")
                test_drive_home_address = current_data.get("test_drive_home_address")
                test_drive_date = current_data.get("test_drive_date")
                test_drive_time = current_data.get("test_drive_time")
                selected_car = current_data.get("selected_car")
                
                if test_drive_name and not _contains_letter(test_drive_name):
                    conversation_manager.update_data(user_id, test_drive_name=None)
                    conversation_manager.update_state(user_id, step="test_drive_name")
                    return (
                        "Looks like I saved a number where your name should be. "
                        "Could you share your name (for example, 'Neha Rao') so I can finish the booking?"
                    )
                
                # Check what's missing
                if not test_drive_name:
                    conversation_manager.update_state(user_id, step="test_drive_name")
                    return (
                        "Perfect! Let's get your test drive booked! 🚗💨\n\n"
                        "To get started, could you please share your name?"
                    )
                elif not test_drive_phone:
                    conversation_manager.update_state(user_id, step="test_drive_phone")
                    return (
                        f"Thanks, {test_drive_name}! Could you please share your 10-digit phone number ?"
                    )
                elif test_drive_has_dl is None:
                    conversation_manager.update_state(user_id, step="test_drive_dl")
                    return ai_response if ai_response else (
                        "Great! Do you have a valid driver's license?"
                    )
                elif not test_drive_location:
                    conversation_manager.update_state(user_id, step="test_drive_location")
                    return ai_response if ai_response else (
                        "Perfect! Where would you prefer the test drive?\n\n"
                        "1️⃣ At our showroom:\n"
                        f"{SHOWROOM_DETAILS}\n\n"
                        "2️⃣ Home pickup (we'll come to your location)"
                    )
                elif test_drive_location == "home" and not test_drive_home_address:
                    conversation_manager.update_state(user_id, step="test_drive_home_address")
                    return ai_response if ai_response else (
                        "Great! We'll arrange a home pickup. Please share the complete pickup address, "
                        "including landmarks and pincode."
                    )
                elif not test_drive_date:
                    conversation_manager.update_state(user_id, step="test_drive_date")
                    return ai_response if ai_response else (
                        "Noted! When would you like the test drive? You can say things like "
                        "'tomorrow', '25th January', or 'next Friday'."
                    )
                elif not test_drive_time:
                    conversation_manager.update_state(user_id, step="test_drive_time")
                    return ai_response if ai_response else (
                        "Great! What time works best for you? For example, '10 am', 'afternoon', or '6:30 pm'."
                    )
                else:
                    # All information collected - create booking
                    try:
                        pickup_address = test_drive_home_address if test_drive_location == "home" else None
                        location_text = (
                            "at our showroom\n" + SHOWROOM_DETAILS
                            if test_drive_location == "showroom"
                            else f"with home pickup at:\n{pickup_address}"
                        )
                        dl_text = "with your driving license" if test_drive_has_dl else "and bring a valid driving license"
                        year_str = f"({selected_car.get('year')})" if selected_car.get('year') else ""
                        variant_str = f" {selected_car.get('variant')}" if selected_car.get('variant') else ""
                        
                        booking_id = await car_db.create_test_drive_booking(
                            user_name=test_drive_name,
                            phone_number=test_drive_phone,
                            car_id=selected_car["id"],
                            has_dl=test_drive_has_dl,
                            location_type=test_drive_location,
                            pickup_address=pickup_address,
                            preferred_date=test_drive_date,
                            time_slot=test_drive_time
                        )
                        
                        # Clear conversation state
                        conversation_manager.clear_state(user_id)
                        
                        return (
                            f"🎉 *Test Drive Booked Successfully!*\n\n"
                            f"*Car:* {selected_car.get('brand', 'N/A')} {selected_car.get('model', 'N/A')}{variant_str} {year_str}\n"
                            f"*Name:* {test_drive_name}\n"
                            f"*Phone:* {test_drive_phone}\n"
                            f"*Location:* {location_text}\n"
                            f"*Date:* {format_test_drive_date(test_drive_date)}\n"
                            f"*Time:* {test_drive_time}\n"
                            f"*Booking ID:* #{booking_id}\n\n"
                            f"Our team will contact you shortly to confirm the details {dl_text}. "
                            f"We're excited to show you this amazing car! 🚗✨\n\n"
                            f"Is there anything else I can help you with?"
                        )
                    except Exception as e:
                        return f"I encountered an error booking your test drive. Please try again or contact us directly. Error: {str(e)}"
            
            # For non-test-drive steps, just return the AI response
            return ai_response if ai_response else "Got it! What's next?"
        
        else:
            # Default: use AI response and update state
            if update_state:
                conversation_manager.update_data(user_id, **update_state)
            if next_step:
                conversation_manager.update_state(user_id, step=next_step)
            
            return ai_response if ai_response else (
                "I'm here to help you find the perfect car! How can I assist you?"
            )
    
    except BrowseCarAnalysisError as e:
        print(f"❌ [browse_car_flow] Analysis error: {e}")
        # Fallback response
        return (
            "I'm having trouble understanding that. Could you please rephrase? "
            "I'm here to help you find the perfect used car! 🚗"
        )
    
    except Exception as e:
        print(f"❌ [browse_car_flow] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return (
            "I encountered an unexpected issue. Please try again or contact us directly. "
            "I'm here to help you find the perfect car! 🚗"
        )
