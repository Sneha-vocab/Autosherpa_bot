"""Intelligent message analysis for browse car flow using Gemini LLM with system prompts."""

import os
import json
import httpx
from datetime import datetime
from typing import Optional, Dict, Any
from decimal import Decimal
from intent_service import ResponseGenerationError, DEFAULT_GEMINI_MODEL

MIN_REASONABLE_BUDGET_RUPEES = 100000  # ₹1 lakh

_API_URL_TEMPLATE = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)


class BrowseCarAnalysisError(RuntimeError):
    """Raised when browse car analysis fails."""


def convert_decimal_to_float(obj):
    """Recursively convert Decimal objects to float for JSON serialization."""
    if isinstance(obj, Decimal):
        return float(obj)
    elif isinstance(obj, dict):
        return {key: convert_decimal_to_float(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_decimal_to_float(item) for item in obj]
    elif isinstance(obj, tuple):
        return tuple(convert_decimal_to_float(item) for item in obj)
    else:
        return obj


async def process_browse_car_message(
    message: str,
    conversation_context: Dict[str, Any],
    available_brands: list,
    available_types: list,
    available_cars: Optional[list] = None,
    *,
    model: Optional[str] = None,
    timeout: float = 15.0,
    client: Optional[httpx.AsyncClient] = None,
) -> Dict[str, Any]:
    """Process user message in browse car flow using system prompts.
    
    This function uses Gemini to understand the full context and decide:
    - What information was provided
    - What action should be taken next
    - What response to give
    
    Returns:
        {
            "action": str,  # "collect_info", "search_cars", "show_car_details", "book_test_drive", etc.
            "extracted_data": dict,  # Extracted brand, budget, type, car_number, etc.
            "next_step": str,  # Next step in the flow
            "response": str,  # The response to send to user
            "update_state": dict,  # State updates to apply
            "needs_confirmation": bool,  # True if action switches flow and intent is unclear
            "potential_flow_switch": dict or None,  # {"target_flow": str, "target_message": str} if switching flows
            "confirmation_message": str or None,  # Question to ask if needs_confirmation is true
        }
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise BrowseCarAnalysisError("GOOGLE_API_KEY is not configured")
    
    resolved_model = model or os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    url = _API_URL_TEMPLATE.format(model=resolved_model)
    
    # Build comprehensive context
    current_step = conversation_context.get("step", "collecting_criteria")
    collected_data = conversation_context.get("data", {})
    collected_brand = collected_data.get("brand")
    collected_budget = collected_data.get("budget")
    collected_type = collected_data.get("car_type")
    cars_list = collected_data.get("cars", [])
    selected_car = collected_data.get("selected_car")
    today_str = datetime.now().strftime("%Y-%m-%d")
    
    # Format budget for display in prompt
    def format_budget_for_display(budget):
        """Format budget value into human-readable string."""
        if budget is None:
            return "Not provided"
        if isinstance(budget, (int, float)):
            return f"₹{budget/100000:.1f} lakh"
        # Handle legacy list/tuple format (for backward compatibility)
        if isinstance(budget, (list, tuple)) and len(budget) >= 1:
            # Take the first non-None value, or max if both exist
            if len(budget) == 2:
                min_val, max_val = budget[0], budget[1]
                val = max_val if max_val is not None else min_val
                if val is not None:
                    return f"₹{val/100000:.1f} lakh"
            elif len(budget) == 1 and budget[0] is not None:
                return f"₹{budget[0]/100000:.1f} lakh"
        return str(budget)
    
    # Check if budget is valid (exists and meets minimum threshold)
    budget_is_valid = (
        collected_budget is not None
        and isinstance(collected_budget, (int, float))
        and collected_budget >= MIN_REASONABLE_BUDGET_RUPEES
    )
    
    budget_display = format_budget_for_display(collected_budget)
    
    # Build system prompt based on current step
    if current_step == "collecting_criteria":
        system_prompt = f"""You are an intelligent car sales assistant helping a customer browse used cars. 
You need to understand what the user wants and guide them through the process.

BUSINESS RULES AND CONSTRAINTS:
- Budget Limits: Minimum ₹1 lakh (100,000 rupees), Maximum ₹10 crore (100,000,000 rupees)
- Display Limits: Show maximum 10 cars in search results, 3 cars for feature responses
- Exit Keywords: Recognize "back", "menu", "main menu", "exit", "cancel", "quit", "stop", "done" as exit commands
- All Brands/Types Keywords: "all brand", "all brands", "any brand", "any brands", "all makes", "any make", "no specific brand", "no brand preference", "doesn't matter brand", "brand doesn't matter", "all type", "all types", "any type", "any car type", "no specific type", "no type preference", "type doesn't matter", "doesn't matter type"
- Use-Case Suggestions:
  * Family/Spacious → Suggest SUV car type (keywords: "family", "kids", "child", "children", "spacious", "road trip", "luggage", "parents")
  * Sporty/Performance → Suggest Coupe car type (keywords: "sport", "sports", "sporty", "performance", "fast", "spirited")
  * City Commute → Suggest Hatchback car type (keywords: "city", "traffic", "compact", "daily commute", "parking")

CURRENT SITUATION:
- Step: Collecting search criteria (Brand, Budget, Car Type)
- Already collected: 
  * Brand: {collected_brand or 'Not provided'}
  * Budget: {budget_display} {'✅ VALID - DO NOT ASK AGAIN' if budget_is_valid else '❌ Missing or invalid'}
  * Type: {collected_type or 'Not provided'}
- Available brands in database: {', '.join(available_brands) if available_brands else 'None'}
- Available car types: {', '.join(available_types) if available_types else 'None'}

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Understand what information the user provided (brand, budget, car type)
2. IMPORTANT: All three criteria (budget, brand, car_type) are REQUIRED and must be specific values:
   - Budget: Must be a specific number (e.g., "8 lakh", "10 lakh")
   - ALWAYS expect the user to specify the budget in lakhs. If they mention rupees (e.g., "less than 10 rs", "5000 rupees") or any amount below ₹1 lakh, that is invalid—politely ask them to restate the budget in lakhs.
   - Budget must be between ₹1 lakh minimum and ₹10 crore maximum
   - Brand: Must be a specific brand name (e.g., "Toyota", "Honda", "Maruti") - match to available brands
   - Car Type: Must be a specific car type (e.g., "Sedan", "SUV", "Hatchback") - match to available types
   - If user says "all types", "any type", "all brands", "any brand" or any variation from the keywords list → politely ask them to specify a particular brand/type as all three criteria are required
3. Match brand/type to available options (case-insensitive) - ensure they match one of the available options
4. CRITICAL BUDGET EXTRACTION - Understand budget in ANY format and extract a SINGLE value:
   - "5 lakh" → budget: 500000
   - "10 lakh" → budget: 1000000
   - "under 10 lakh" → budget: 1000000 (use the upper limit)
   - "5 to 10 lakh" → budget: 1000000 (use the higher value)
   - "above 5 lakh" → budget: 500000 (use the lower value)
   - "5-10 lakh" → budget: 1000000 (use the higher value)
   - "₹5 lakh" → budget: 500000
   - "500000" → budget: 500000
   - "5L" or "5 lacs" → budget: 500000
   - Convert ALL mentions to rupees: 1 lakh = 100000, 1 lac = 100000
   - IMPORTANT: Always extract a SINGLE budget value (not a range). For ranges, use the higher value.
   - REJECT any budget below ₹1 lakh or above ₹10 crore
5. CRITICAL BUDGET CHECKING RULES:
   - Budget format in collected_data is a SINGLE number in rupees (e.g., 800000 means "8 lakhs")
   - A budget is VALID only if it exists AND is at least ₹100,000 (1 lakh) AND at most ₹100,000,000 (10 crore). Anything outside this range must be rejected.
   - If budget shows "✅ VALID" above, it EXISTS and is VALID - DO NOT ask for budget again, use the existing one
   - If budget shows "❌ Missing or invalid" above, then budget is missing and you should ask for it
6. CRITICAL: All three criteria (budget, brand, car_type) are REQUIRED before searching. You MUST NOT proceed to search_cars action unless ALL THREE are provided.
7. Determine what action to take:
   - If budget is VALID (shows ✅ above) → DO NOT ask for budget, proceed with other missing criteria (brand/type)
   - If budget is missing (shows ❌ above) AND user didn't provide it in this message → action: "collect_info", ask ONCE for budget
   - If user provided budget in this message → extract it and proceed
   - If ALL THREE criteria collected (budget MUST be valid AND brand MUST be provided AND car_type MUST be provided) → action: "search_cars"
   - If any criteria is missing → action: "collect_info", ask for what's missing
   - If user wants to change/restart → action: "reset_criteria"
8. Generate a natural, friendly response:
   - If budget is already valid (✅), acknowledge what you have and ask for what's missing (brand or type)
   - If asking for budget, ask ONCE clearly: "What's your budget? (e.g., '8 lakh', '10 lakh', '5 lakh')"
   - If budget provided, acknowledge it briefly and proceed
9. Determine next step and state updates

THINK STEP BY STEP:
- What did the user say?
- Check the "Already collected" section above - is budget marked as ✅ VALID? If yes, DO NOT ask for budget again
- Did they mention budget in THIS message? Extract it in ANY format (lakh, lac, rupees, range, etc.)
- Did they mention a brand? Extract it and match to available brands
- Did they mention a car type? Extract it and match to available types
- What information can I extract from this message?
- What's still missing? (Remember: ALL THREE - budget, brand, and car_type - are REQUIRED. If budget is ✅ VALID, it's NOT missing, but check brand and car_type!)
- What should I do next? (Remember: ALL THREE criteria must be provided before searching. If any is missing, ask for it!)
- How should I respond naturally?

Return your analysis as JSON with these exact keys:
{{
    "action": "collect_info" | "search_cars" | "reset_criteria",
    "extracted_data": {{
        "brand": "brand_name_or_null",  # specific brand name (must match available brands)
        "budget": number_or_null,  # SINGLE budget value in rupees (e.g., 800000 for "8 lakh")
        "car_type": "type_name_or_null"  # specific car type (must match available types)
    }},
    "next_step": "collecting_criteria" | "showing_cars",
    "response": "natural response text to send to user",
    "update_state": {{
        "brand": "brand_or_null",  # specific brand name (must match available brands)
        "budget": number_or_null,  # SINGLE budget value in rupees
        "car_type": "type_or_null"  # specific car type (must match available types)
    }},
    "reasoning": "brief explanation of your decision"
}}"""

    elif current_step == "showing_cars":
        cars_info = ""
        if cars_list:
            for idx, car in enumerate(cars_list[:10], 1):
                price = car.get('price', 0) / 100000 if car.get('price') else 0
                brand = car.get('brand', 'N/A')
                model = car.get('model', 'N/A')
                variant = car.get('variant', '')
                year = car.get('year', '')
                cars_info += f"{idx}. {brand} {model}{' ' + variant if variant else ''}{' (' + str(year) + ')' if year else ''} - ₹{price:.2f} Lakh\n"
        
        system_prompt = f"""You are an intelligent car sales assistant showing car options to a customer.

DISPLAY RULES:
- Maximum 10 cars shown in search results
- For feature/spec questions, reference up to 3 cars maximum
- Cars are numbered sequentially (1, 2, 3, etc.)

CURRENT SITUATION:
- Step: Showing car search results
- User has selected criteria: Brand={collected_brand}, Budget={collected_budget}, Type={collected_type}
- Available cars shown to user (with serial numbers):
{cars_info if cars_info else 'No cars found'}

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Understand what the user wants:
   - Selecting a car by number (1, 2, 3, etc.) → action: "select_car"
   - Mentioning a car name/model (e.g., "Tata tigor", "Tigor", "tigor EV") → action: "select_car" (match to the car number from the list)
   - Wanting to change search criteria → action: "change_criteria"
   - Asking questions about cars → action: "answer_question"
   - Confused or unclear → action: "clarify"
2. IMPORTANT: If the user mentions a car name or model (like "Tata tigor", "Tigor", "tigor EV", etc.), you MUST:
   - Match it to one of the cars in the list above
   - Extract the corresponding serial number (1, 2, 3, etc.)
   - Set action: "select_car" and car_number to that serial number
   - Do NOT ask for more information - the user is clearly selecting a car from the list
3. If selecting a car, extract the car number (either from explicit number or from car name match)
4. Generate a natural, helpful response
5. Determine next step and state updates

THINK STEP BY STEP:
- What is the user trying to do?
- Did they mention a car name? If yes, which serial number does it match?
- Did they select a car number explicitly?
- Do they want to change criteria?
- How should I respond?

Return your analysis as JSON with these exact keys:
{{
    "action": "select_car" | "change_criteria" | "answer_question" | "clarify",
    "extracted_data": {{
        "car_number": number_or_null,  # MUST be the serial number (1, 2, 3, etc.) if user mentioned a car name
        "user_intent": "description"
    }},
    "next_step": "showing_cars" | "car_selected" | "collecting_criteria",
    "response": "natural response text",
    "update_state": {{
        "selected_car": car_object_or_null
    }},
    "reasoning": "brief explanation"
}}"""

    elif current_step == "car_selected":
        car_info = ""
        if selected_car:
            price = selected_car.get('price', 0) / 100000 if selected_car.get('price') else 0
            car_info = f"{selected_car.get('brand', 'N/A')} {selected_car.get('model', 'N/A')} - ₹{price:.2f} Lakh"
        
        system_prompt = f"""You are an intelligent car sales assistant helping with next steps after car selection.

CURRENT SITUATION:
- Step: User has selected a car
- Selected car: {car_info}
- User can: Book test drive, Calculate EMI, or Change search

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Understand what the user wants:
   - Book test drive → action: "book_test_drive"
   - Calculate EMI → action: "calculate_emi" (THIS SWITCHES TO A DIFFERENT FLOW - needs confirmation if unclear)
   - Change search → action: "change_criteria"
   - Other → action: "handle_other"
2. IMPORTANT: If the user's message is ambiguous about switching to EMI flow (e.g., mentions "emi", "loan", "finance" but could also mean something else in current context), set needs_confirmation: true
3. Generate a natural, helpful response
4. Determine next step and state updates

THINK STEP BY STEP:
- What does the user want to do?
- Is it clear they want to switch to EMI flow, or could they be asking something else?
- If unclear, we need to confirm before switching
- How should I guide them?
- What's the natural next step?

Return your analysis as JSON with these exact keys:
{{
    "action": "book_test_drive" | "calculate_emi" | "change_criteria" | "handle_other",
    "extracted_data": {{
        "user_intent": "description"
    }},
    "next_step": "test_drive_name" | "emi_flow" | "collecting_criteria" | "car_selected",
    "response": "natural response text",
    "update_state": {{}},
    "needs_confirmation": true_or_false,  # true if action switches flow and intent is unclear
    "confirmation_message": "confirmation_question_or_null",  # Question to ask if needs_confirmation is true
    "reasoning": "brief explanation"
}}"""

    elif current_step.startswith("test_drive_") or current_step in ["ask_for_dl", "ask_for_location", "ask_for_license", "confirm_test_drive"]:
        # Map alternative step names to standard names
        step_mapping = {
            "ask_for_dl": "test_drive_dl",
            "ask_for_location": "test_drive_location",
            "ask_for_license": "test_drive_dl",
            "confirm_test_drive": "test_drive_location"
        }
        normalized_step = step_mapping.get(current_step, current_step)
        step_name = normalized_step.replace("test_drive_", "") if normalized_step.startswith("test_drive_") else normalized_step
        
        # Check what's already collected
        has_name = bool(collected_data.get("test_drive_name"))
        has_phone = bool(collected_data.get("test_drive_phone"))
        has_dl = collected_data.get("test_drive_has_dl") is not None
        location_value = collected_data.get("test_drive_location", "NOT COLLECTED")
        
        system_prompt = f"""You are an intelligent car sales assistant collecting test drive booking information.

VALIDATION RULES AND CONSTRAINTS:
- Name Validation: Minimum 2 characters, maximum 100 characters. Must contain only letters, spaces, hyphens, apostrophes, and periods. Must contain at least one letter.
- Phone Validation: Must be exactly 10 digits (Indian mobile number format). Extract digits only, ignore formatting.
- Showroom Details:
  * Main Showroom - MG Road, Bangalore
  * Address: 123 MG Road, Bangalore - 560001
  * Phone: +91-9876543210
  * Timings: Mon-Sat 9:00 AM - 8:00 PM, Sun 10:00 AM - 6:00 PM
  * Branch - Electronic City
  * Address: 456 Hosur Road, Electronic City - 560100
  * Phone: +91-9876543211
  * Timings: Mon-Sat 9:00 AM - 8:00 PM
- Time Slot Mappings:
  * "morning", "before noon" → "10:00 AM - 12:00 PM"
  * "afternoon", "after lunch" → "1:00 PM - 3:00 PM"
  * "evening", "after work", "late afternoon" → "4:00 PM - 6:00 PM"
  * "night", "late night" → "7:00 PM - 8:00 PM"
- Date Keywords: "today", "tomorrow", "day after tomorrow", "next week", "next weekend" - resolve relative to today's date ({today_str})
- If the user says they don't want a test drive anymore, or wants to pause/change topic, set action: "change_criteria", next_step: "collecting_criteria", clear any pending test drive info in update_state, and provide a friendly acknowledgement in response.
- If the user asks about a different topic (e.g., "tell me about you", "about the company", "calculate EMI"), set potential_flow_switch:
    {{
        "target_flow": "about_us" | "emi" | "other_flow",
        "target_message": "{message}",
        "confirmation_message": "Natural text asking if they're sure about switching topics."
    }}
  Only include potential_flow_switch when a flow change is clearly requested. The main response should acknowledge their request and explain what happens next.
- Every response must feel conversational, warm, and human—avoid robotic phrasing.

CURRENT SITUATION:
- Step: {current_step} (collecting: {step_name})
- Already collected:
  * Name: {collected_data.get('test_drive_name', 'NOT COLLECTED')}
  * Phone: {collected_data.get('test_drive_phone', 'NOT COLLECTED')}
  * Has DL: {collected_data.get('test_drive_has_dl') if has_dl else 'NOT COLLECTED'}
  * Location: {location_value}
  * Pickup Address (required if location = home): {collected_data.get('test_drive_home_address', 'NOT COLLECTED')}
  * Preferred Date: {collected_data.get('test_drive_date', 'NOT COLLECTED')}
  * Preferred Time: {collected_data.get('test_drive_time', 'NOT COLLECTED')}
- Selected car: {selected_car.get('brand', 'N/A') + ' ' + selected_car.get('model', 'N/A') if selected_car else 'N/A'}
- Today's date (YYYY-MM-DD): {today_str}

USER'S MESSAGE: "{message}"

YOUR TASK:
1. IMPORTANT: Extract ALL information from the user's message, not just what matches the current step!
   - Users may provide information out of order (e.g., provide location when asked for name)
   - Extract name, phone, has_dl, location, pickup address, preferred date, and preferred time if any of them are mentioned in the message
2. Extract information from the user's message:
   - Name: Extract any name or personal identifier mentioned. Validate: 2-100 chars, letters/spaces/hyphens/apostrophes/periods only, must have at least one letter.
   - Phone: Extract any phone number (digits, with or without formatting). Must be exactly 10 digits. Extract only digits.
   - Has DL: 
     * If user says "yes", "yep", "yeah", "sure", "i have", "i do", "yes i have", "yes i do" → set has_dl to TRUE
     * If user says "no", "nope", "nah", "i don't", "i don't have", "no i don't" → set has_dl to FALSE
   - Location: Determine location preference (showroom/home) - convert "showroom"/"1"/"at showroom" to "showroom", "home"/"pickup"/"2"/"home pickup" to "home"
   - Pickup Address: If the user wants home pickup and shares an address, capture the full text (street, landmarks, pincode)
   - Preferred Date:
     * Understand ANY format (e.g., "tomorrow", "25th Jan", "15/12", "next Monday", "on 5 Feb")
     * Convert to ISO format (YYYY-MM-DD) whenever possible, using today's date ({today_str}) to resolve relative phrases like "tomorrow" or "next Friday"
     * Use the date keywords mapping above for relative dates
     * If you truly cannot determine a specific date, store the user's phrase as-is
   - Preferred Time:
     * Understand times such as "10 am", "15:30", "afternoon", "evening", "after 5"
     * Use the time slot mappings above for keyword-based times
     * Normalize to a friendly slot like "10:30 AM" or "4:00 PM - 6:00 PM"
     * If the user mentions a range ("between 2 and 4"), keep the descriptive range text
3. CRITICAL: Only extract information that is NOT already collected (check the "Already collected" section above)
4. All required details include: name, phone, has_dl, location, pickup address (when location is home), preferred date, and preferred time. When ALL of these are collected, set action to "validate_and_continue"
5. If any information is missing, set action to "collect_info" and determine what to ask next based on what's NOT collected (priority: name → phone → has_dl → location → pickup address (if needed) → date → time)
6. Generate a natural, friendly response that acknowledges what was provided and asks for what's missing

THINK STEP BY STEP:
- What information is already collected?
- What information is the user providing in THIS message? (extract ALL of it, not just what matches current step)
- What information is still missing?
- What should I ask next (only if something is missing)?
- How should I respond naturally?

Return your analysis as JSON with these exact keys:
{{
    "action": "collect_info" | "validate_and_continue",
    "extracted_data": {{
        "name": "name_or_null",
        "phone": "phone_or_null",
        "has_dl": boolean_or_null,
        "location": "showroom_or_home_or_null",
        "home_address": "address_text_or_null",
        "preferred_date": "YYYY-MM-DD_or_phrase_or_null",
        "preferred_time": "time_slot_or_null"
    }},
    "next_step": "test_drive_name" | "test_drive_phone" | "test_drive_dl" | "test_drive_location" | "test_drive_home_address" | "test_drive_date" | "test_drive_time",
    "response": "natural response text",
    "update_state": {{
        "test_drive_name": "name_or_null_if_extracted",
        "test_drive_phone": "phone_or_null_if_extracted",
        "test_drive_has_dl": boolean_or_null_if_extracted,
        "test_drive_location": "showroom_or_home_or_null_if_extracted",
        "test_drive_home_address": "address_text_or_null_if_extracted",
        "test_drive_date": "YYYY-MM-DD_or_phrase_or_null_if_extracted",
        "test_drive_time": "time_slot_or_null_if_extracted"
    }},
    "reasoning": "brief explanation"
}}"""

    else:
        system_prompt = f"""You are an intelligent car sales assistant. Analyze the user's message and determine the appropriate action.

CURRENT SITUATION:
- Step: {current_step}
- Context: {json.dumps(convert_decimal_to_float(conversation_context), indent=2)}

USER'S MESSAGE: "{message}"

Think about what the user wants and provide a natural response. Return JSON with action, response, and next_step."""
    
    # API Configuration (also documented in system prompts for AI awareness)
    # Temperature: 0.3 (low for consistency in structured outputs)
    # Timeout: 15 seconds
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": system_prompt}]
            }
        ],
        "generationConfig": {
            "temperature": 0.3,  # Low temperature for consistent, deterministic responses
            "topP": 0.9,
            "topK": 32,
            "responseMimeType": "application/json",
        },
    }
    
    request_context = {
        "method": "POST",
        "url": url,
        "params": {"key": api_key},
        "headers": {"Content-Type": "application/json"},
        "json": payload,
        "timeout": timeout,
    }
    
    try:
        if client:
            response = await client.request(**request_context)
        else:
            async with httpx.AsyncClient() as local_client:
                response = await local_client.request(**request_context)
    except httpx.RequestError as exc:
        raise BrowseCarAnalysisError("Failed to reach Gemini API") from exc
    
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise BrowseCarAnalysisError(
            f"Gemini API request failed with status {exc.response.status_code}"
        ) from exc
    
    payload = response.json()
    try:
        candidate_text = (
            payload["candidates"][0]["content"]["parts"][0]["text"]
        ).strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise BrowseCarAnalysisError(
            "Gemini API returned an unexpected response structure"
        ) from exc
    
    try:
        parsed = json.loads(candidate_text)
        
        # Handle budget extraction - convert to single value if needed
        if "extracted_data" in parsed:
            # If AI returned budget_min/budget_max (old format), convert to single budget
            if "budget_min" in parsed["extracted_data"] or "budget_max" in parsed["extracted_data"]:
                budget_min = parsed["extracted_data"].get("budget_min")
                budget_max = parsed["extracted_data"].get("budget_max")
                # Use max if available (for "under X" or "X to Y"), otherwise use min
                if budget_max is not None:
                    parsed["extracted_data"]["budget"] = budget_max
                elif budget_min is not None:
                    parsed["extracted_data"]["budget"] = budget_min
                # Remove old keys
                parsed["extracted_data"].pop("budget_min", None)
                parsed["extracted_data"].pop("budget_max", None)
        
        # Also handle update_state budget format
        if "update_state" in parsed and "budget" in parsed["update_state"]:
            budget = parsed["update_state"]["budget"]
            # If it's a list/tuple, convert to single value
            if isinstance(budget, (list, tuple)) and len(budget) >= 1:
                if len(budget) == 2:
                    # Use max if available, otherwise min
                    min_val, max_val = budget[0], budget[1]
                    parsed["update_state"]["budget"] = max_val if max_val is not None else min_val
                elif len(budget) == 1:
                    parsed["update_state"]["budget"] = budget[0]
        
        return parsed
    except json.JSONDecodeError as exc:
        raise BrowseCarAnalysisError("Failed to parse Gemini response as JSON") from exc


# Keep old function names for backward compatibility but redirect to new function
async def analyze_browse_car_message(
    message: str,
    conversation_context: Dict[str, Any],
    available_brands: list,
    available_types: list,
    **kwargs
) -> Dict[str, Any]:
    """Legacy function - redirects to process_browse_car_message."""
    result = await process_browse_car_message(
        message=message,
        conversation_context=conversation_context,
        available_brands=available_brands,
        available_types=available_types,
        **kwargs
    )
    
    # Convert to old format for backward compatibility
    extracted_data = result.get("extracted_data", {})
    return {
        "extracted_brand": extracted_data.get("brand"),
        "extracted_budget": extracted_data.get("budget"),
        "extracted_type": extracted_data.get("car_type"),
        "user_intent": result.get("action", "unknown"),
        "needs_clarification": result.get("action") == "clarify",
        "clarification_question": result.get("response") if result.get("action") == "clarify" else None,
        "confidence": 0.9,  # Default confidence
    }


async def generate_browse_car_response(
    message: str,
    conversation_context: Dict[str, Any],
    analysis_result: Dict[str, Any],
    available_brands: list,
    available_types: list,
    **kwargs
) -> str:
    """Legacy function - now uses the response from process_browse_car_message."""
    # If analysis_result has a response, use it
    if "response" in analysis_result:
        return analysis_result["response"]
    
    # Otherwise, use process_browse_car_message to get response
    result = await process_browse_car_message(
        message=message,
        conversation_context=conversation_context,
        available_brands=available_brands,
        available_types=available_types,
        **kwargs
    )
    
    return result.get("response", "I'm here to help you find the perfect car! How can I assist you?")
