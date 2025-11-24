"""Intelligent message analysis for About Us flow using Gemini LLM with system prompts."""

import os
import json
import httpx
from typing import Optional, Dict, Any
from intent_service import ResponseGenerationError, DEFAULT_GEMINI_MODEL

_API_URL_TEMPLATE = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)


class AboutUsAnalysisError(RuntimeError):
    """Raised when About Us analysis fails."""


# About Us menu options
ABOUT_US_OPTIONS = [
    "Our Company Story",
    "Why Choose Us",
    "Our Locations",
    "Our Services",
    "Achievements & Awards",
    "Contact Our Team"
]

# Contact options
CONTACT_OPTIONS = [
    "Call us now",
    "Request a callback",
    "Visit our showroom"
]

# Callback time slots
CALLBACK_TIME_SLOTS = [
    "Morning (9 AM - 12 PM)",
    "Afternoon (12 PM - 4 PM)",
    "Evening (4 PM - 8 PM)"
]


async def process_about_us_message(
    message: str,
    conversation_context: Dict[str, Any],
    *,
    model: Optional[str] = None,
    timeout: float = 15.0,
    client: Optional[httpx.AsyncClient] = None,
) -> Dict[str, Any]:
    """Process user message in About Us flow using system prompts.
    
    Returns:
        {
            "action": str,  # "show_menu", "show_company_story", "show_why_choose_us", "show_locations", "show_services", "show_achievements", "contact_team", "collect_callback_info", "confirm_callback", etc.
            "extracted_data": dict,  # Extracted information
            "next_step": str,  # Next step in the flow
            "response": str,  # The response to send to user
            "update_state": dict,  # State updates to apply
        }
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise AboutUsAnalysisError("GOOGLE_API_KEY is not configured")
    
    resolved_model = model or os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    url = _API_URL_TEMPLATE.format(model=resolved_model)
    
    # Build comprehensive context
    current_step = conversation_context.get("step", "showing_menu")
    collected_data = conversation_context.get("data", {})
    
    # Build system prompt based on current step
    if current_step == "showing_menu":
        system_prompt = f"""You are an intelligent assistant helping customers learn about Sherpa Hyundai.

CURRENT SITUATION:
- Step: Showing About Us menu
- Available options:
1. Our Company Story
2. Why Choose Us
3. Our Locations
4. Our Services
5. Achievements & Awards
6. Contact Our Team

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Determine which option the user selected (by number, name, or intent)
2. Generate a natural response
3. Set the appropriate action and next step

Return your analysis as JSON with these exact keys:
{{
    "action": "show_company_story" | "show_why_choose_us" | "show_locations" | "show_services" | "show_achievements" | "contact_team" | "show_menu",
    "extracted_data": {{}},
    "next_step": "showing_company_story" | "showing_why_choose_us" | "showing_locations" | "showing_services" | "showing_achievements" | "contacting_team" | "showing_menu",
    "response": "natural response text",
    "update_state": {{}}
}}"""

    elif current_step == "showing_company_story":
        system_prompt = f"""You are an intelligent assistant showing company story information.

CURRENT SITUATION:
- Step: Showing Company Story
- User can: Navigate to other sections or go back

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Determine if user wants to navigate to another section or go back
2. Generate appropriate response

Return your analysis as JSON with these exact keys:
{{
    "action": "show_why_choose_us" | "show_locations" | "show_services" | "show_achievements" | "contact_team" | "show_menu" | "stay",
    "extracted_data": {{}},
    "next_step": "showing_why_choose_us" | "showing_locations" | "showing_services" | "showing_achievements" | "contacting_team" | "showing_menu" | "showing_company_story",
    "response": "natural response text",
    "update_state": {{}}
}}"""

    elif current_step == "showing_why_choose_us":
        system_prompt = f"""You are an intelligent assistant showing why choose us information.

CURRENT SITUATION:
- Step: Showing Why Choose Us
- User can: Visit showroom, Browse cars, Contact us, or go back

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Determine user's intent (visit showroom, browse cars, contact, or navigate)
2. Generate appropriate response

Return your analysis as JSON with these exact keys:
{{
    "action": "show_locations" | "browse_cars" | "contact_team" | "show_menu" | "stay",
    "extracted_data": {{}},
    "next_step": "showing_locations" | "browsing_cars" | "contacting_team" | "showing_menu" | "showing_why_choose_us",
    "response": "natural response text",
    "update_state": {{}}
}}"""

    elif current_step == "showing_locations":
        system_prompt = f"""You are an intelligent assistant showing location information.

CURRENT SITUATION:
- Step: Showing Locations
- User can: Call to confirm, Browse cars, or go back

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Determine user's intent (call, browse cars, or navigate)
2. Generate appropriate response

Return your analysis as JSON with these exact keys:
{{
    "action": "contact_team" | "browse_cars" | "show_menu" | "stay",
    "extracted_data": {{}},
    "next_step": "contacting_team" | "browsing_cars" | "showing_menu" | "showing_locations",
    "response": "natural response text",
    "update_state": {{}}
}}"""

    elif current_step == "showing_services":
        system_prompt = f"""You are an intelligent assistant showing services information.

CURRENT SITUATION:
- Step: Showing Services
- User can: Book a service, Browse cars, Talk to team, or go back

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Determine user's intent (book service, browse cars, contact, or navigate)
2. Generate appropriate response

Return your analysis as JSON with these exact keys:
{{
    "action": "book_service" | "browse_cars" | "contact_team" | "show_menu" | "stay",
    "extracted_data": {{}},
    "next_step": "booking_service" | "browsing_cars" | "contacting_team" | "showing_menu" | "showing_services",
    "response": "natural response text",
    "update_state": {{}}
}}"""

    elif current_step == "showing_achievements":
        system_prompt = f"""You are an intelligent assistant showing achievements information.

CURRENT SITUATION:
- Step: Showing Achievements
- User can: Navigate to other sections or go back

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Determine if user wants to navigate to another section or go back
2. Generate appropriate response

Return your analysis as JSON with these exact keys:
{{
    "action": "show_company_story" | "show_why_choose_us" | "show_locations" | "show_services" | "contact_team" | "show_menu" | "stay",
    "extracted_data": {{}},
    "next_step": "showing_company_story" | "showing_why_choose_us" | "showing_locations" | "showing_services" | "contacting_team" | "showing_menu" | "showing_achievements",
    "response": "natural response text",
    "update_state": {{}}
}}"""

    elif current_step == "contacting_team":
        system_prompt = f"""You are an intelligent assistant helping customers contact the team.

CURRENT SITUATION:
- Step: Contact Our Team
- Available options:
1. Call us now
2. Request a callback
3. Visit our showroom

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Determine which contact option the user selected
2. Generate appropriate response

Return your analysis as JSON with these exact keys:
{{
    "action": "show_call_numbers" | "request_callback" | "show_locations" | "stay",
    "extracted_data": {{}},
    "next_step": "showing_call_numbers" | "collecting_callback_time" | "showing_locations" | "contacting_team",
    "response": "natural response text",
    "update_state": {{}}
}}"""

    elif current_step == "collecting_callback_time":
        system_prompt = f"""You are an intelligent assistant collecting callback time preference.

CURRENT SITUATION:
- Step: Collecting Callback Time
- Available time slots:
1. Morning (9 AM - 12 PM)
2. Afternoon (12 PM - 4 PM)
3. Evening (4 PM - 8 PM)

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Extract the time slot preference
2. Generate appropriate response
3. Move to collecting customer details

Return your analysis as JSON with these exact keys:
{{
    "action": "collect_callback_info",
    "extracted_data": {{
        "callback_time": "Morning (9 AM - 12 PM)" | "Afternoon (12 PM - 4 PM)" | "Evening (4 PM - 8 PM)" | null
    }},
    "next_step": "collecting_callback_details",
    "response": "natural response text asking for name, phone, and query",
    "update_state": {{
        "callback_time": "time_slot_or_null"
    }}
}}"""

    elif current_step == "collecting_callback_details":
        system_prompt = f"""You are an intelligent assistant collecting callback details.

CURRENT SITUATION:
- Step: Collecting Callback Details
- Already collected: {json.dumps(collected_data, indent=2)}
- Need: Name, Phone Number, Query/What they need help with

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Extract name, phone number, and query from the message
2. Determine if all information is collected
3. Generate appropriate response

Return your analysis as JSON with these exact keys:
{{
    "action": "collect_callback_info" | "confirm_callback",
    "extracted_data": {{
        "name": "name_or_null",
        "phone": "phone_or_null",
        "query": "query_or_null"
    }},
    "next_step": "collecting_callback_details" | "confirming_callback",
    "response": "natural response text",
    "update_state": {{
        "callback_name": "name_or_null",
        "callback_phone": "phone_or_null",
        "callback_query": "query_or_null"
    }}
}}"""

    elif current_step == "confirming_callback":
        system_prompt = f"""You are an intelligent assistant confirming callback details.

CURRENT SITUATION:
- Step: Confirming Callback
- Callback details collected

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Confirm the callback is scheduled
2. Provide confirmation message

Return your analysis as JSON with these exact keys:
{{
    "action": "callback_confirmed",
    "extracted_data": {{}},
    "next_step": "callback_confirmed",
    "response": "confirmation message",
    "update_state": {{}}
}}"""

    else:
        system_prompt = f"""You are an intelligent assistant helping customers learn about Sherpa Hyundai.

CURRENT SITUATION:
- Step: {current_step}
- Context: {json.dumps(collected_data, indent=2)}

USER'S MESSAGE: "{message}"

Think about what the user wants and provide a natural response. Return JSON with action, response, and next_step."""

    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": system_prompt}]
            }
        ],
        "generationConfig": {
            "temperature": 0.3,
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
        raise AboutUsAnalysisError("Failed to reach Gemini API") from exc

    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise AboutUsAnalysisError(
            f"Gemini API request failed with status {exc.response.status_code}"
        ) from exc

    payload = response.json()
    try:
        candidate_text = (
            payload["candidates"][0]["content"]["parts"][0]["text"]
        ).strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise AboutUsAnalysisError(
            "Gemini API returned an unexpected response structure"
        ) from exc

    try:
        parsed = json.loads(candidate_text)
        return parsed
    except json.JSONDecodeError as exc:
        raise AboutUsAnalysisError("Failed to parse Gemini response as JSON") from exc

