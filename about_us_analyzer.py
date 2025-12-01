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
- Available topics:
- Our Company Story
- Why Choose Us
- Our Locations
- Our Services
- Achievements & Awards
- Contact Our Team

USER'S MESSAGE: "{message}"

CRITICAL TASK:
You MUST extract the user's intent and route them to the appropriate section. DO NOT return "show_menu" unless the user explicitly asks for the menu or their message is completely unclear.

INTENT MAPPING RULES (MUST FOLLOW):
1. Company/Story/History → "show_company_story"
   Keywords: "company", "story", "history", "background", "tell me about you", "who are you", "about the company", "i want to know about the company", "company information"
   Example messages: "i want to know about the company", "tell me about your company", "company story", "who are you"

2. Locations/Address/Showroom → "show_locations"
   Keywords: "location", "locations", "address", "showroom", "where are you", "branches", "visit", "showroom location", "where is your showroom"
   Example messages: "showroom location", "where are you located", "address", "locations"

3. Services → "show_services"
   Keywords: "services", "what do you offer", "what services", "help with", "what can you do"
   Example messages: "what services do you offer", "services", "what do you offer"

4. Achievements/Awards → "show_achievements"
   Keywords: "achievements", "awards", "recognition", "milestones", "accomplishments"
   Example messages: "what are your achievements", "achievements", "awards"

5. Contact/Team → "contact_team"
   Keywords: "contact", "call", "speak to someone", "talk to team", "get in touch", "reach out", "contact you"
   Example messages: "I want to contact you", "contact", "call you"

6. Why Choose Us → "show_why_choose_us"
   Keywords: "why choose", "why us", "what makes you special", "benefits", "advantages"
   Example messages: "why should I choose you", "why choose us"

7. Menu/Back → "show_menu" (ONLY if explicitly requested)
   Keywords: "menu", "back", "go back", "main menu", "start over"
   Example messages: "show menu", "go back"

ANALYSIS PROCESS:
1. Read the user's message: "{message}"
2. Identify which category it matches (1-7 above)
3. Return the corresponding action
4. DO NOT default to "show_menu" - be proactive in understanding intent

REQUIRED OUTPUT FORMAT:
Return your analysis as JSON with these exact keys:
{{
    "action": "show_company_story" | "show_why_choose_us" | "show_locations" | "show_services" | "show_achievements" | "contact_team" | "show_menu",
    "extracted_data": {{}},
    "next_step": "showing_company_story" | "showing_why_choose_us" | "showing_locations" | "showing_services" | "showing_achievements" | "contacting_team" | "showing_menu",
    "response": "brief acknowledgment (will be replaced by formatted content)",
    "update_state": {{}}
}}

EXAMPLES OF CORRECT BEHAVIOR:
- User: "i want to know about the company" → {{"action": "show_company_story", "next_step": "showing_company_story", "response": "Here's our company story..."}}
- User: "showroom location" → {{"action": "show_locations", "next_step": "showing_locations", "response": "Here are our locations..."}}
- User: "what services do you offer?" → {{"action": "show_services", "next_step": "showing_services", "response": "Here are our services..."}}
- User: "I want to contact you" → {{"action": "contact_team", "next_step": "contacting_team", "response": "I'd be happy to connect you..."}}

Now analyze the user's message and return the appropriate action:"""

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
- Call us now
- Request a callback
- Visit our showroom

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Understand the user's intent from their natural language message
2. Determine which contact option they prefer
3. Generate appropriate response

IMPORTANT RULES:
- If user wants to call, "call you", "phone number", "contact number", "call now" → action: "show_call_numbers", next_step: "showing_call_numbers"
- If user wants callback, "call me back", "callback", "call me", "call back" → action: "request_callback", next_step: "collecting_callback_time"
- If user wants to visit, "visit", "come to showroom", "location", "address" → action: "show_locations", next_step: "showing_locations"
- If user's message is unclear → action: "stay", next_step: "contacting_team"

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
- Morning (9 AM - 12 PM)
- Afternoon (12 PM - 4 PM)
- Evening (4 PM - 8 PM)

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Extract the time slot preference from natural language
2. Understand variations like "morning", "afternoon", "evening", "9am", "after 5pm", etc.
3. Map to the correct time slot format
4. Generate appropriate response
5. Move to collecting customer details

IMPORTANT RULES:
- "morning", "9am", "10am", "before noon", "early" → "Morning (9 AM - 12 PM)"
- "afternoon", "1pm", "2pm", "3pm", "midday" → "Afternoon (12 PM - 4 PM)"
- "evening", "4pm", "5pm", "6pm", "7pm", "after 4", "late" → "Evening (4 PM - 8 PM)"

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

