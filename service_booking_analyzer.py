"""Intelligent message analysis for service booking flow using Gemini LLM with system prompts."""

import os
import json
import httpx
from typing import Optional, Dict, Any
from intent_service import ResponseGenerationError, DEFAULT_GEMINI_MODEL

_API_URL_TEMPLATE = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)


class ServiceBookingAnalysisError(RuntimeError):
    """Raised when service booking analysis fails."""


# Available services
AVAILABLE_SERVICES = [
    "New Car Sales",
    "Certified Pre-Owned Cars",
    "Vehicle Servicing & Repairs",
    "Bodyshop & Insurance Claims",
    "Finance & Loan Assistance",
    "Car Insurance & Renewals",
    "RC Transfer & Documentation"
]

# Service types for vehicle servicing
SERVICE_TYPES = [
    "Regular Service",
    "Major Service",
    "Accident Repair",
    "Insurance Claim",
    "Other"
]


async def process_service_booking_message(
    message: str,
    conversation_context: Dict[str, Any],
    available_brands: list,
    *,
    model: Optional[str] = None,
    timeout: float = 15.0,
    client: Optional[httpx.AsyncClient] = None,
) -> Dict[str, Any]:
    """Process user message in service booking flow using system prompts.
    
    Returns:
        {
            "action": str,  # "select_service", "collect_vehicle_details", "collect_service_type", "collect_customer_details", "create_booking", etc.
            "extracted_data": dict,  # Extracted service, make, model, year, registration, service_type, name, phone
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
        raise ServiceBookingAnalysisError("GOOGLE_API_KEY is not configured")
    
    resolved_model = model or os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    url = _API_URL_TEMPLATE.format(model=resolved_model)
    
    # Build comprehensive context
    current_step = conversation_context.get("step", "showing_services")
    collected_data = conversation_context.get("data", {})
    selected_service = collected_data.get("service")
    make = collected_data.get("make")
    car_model = collected_data.get("model")
    year = collected_data.get("year")
    registration = collected_data.get("registration_number")
    service_type = collected_data.get("service_type")
    customer_name = collected_data.get("customer_name")
    phone_number = collected_data.get("phone_number")
    
    # Build system prompt based on current step
    if current_step == "showing_services":
        system_prompt = f"""You are an intelligent service booking assistant helping a customer book a car service.

CURRENT SITUATION:
- Step: Showing available services
- Available services:
1. New Car Sales
2. Certified Pre-Owned Cars
3. Vehicle Servicing & Repairs
4. Bodyshop & Insurance Claims
5. Finance & Loan Assistance
6. Car Insurance & Renewals
7. RC Transfer & Documentation

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Understand what the user wants:
   - Selecting a service by number (1, 2, 3, etc.) → action: "select_service"
   - Wanting to browse cars → action: "browse_cars" (THIS SWITCHES TO A DIFFERENT FLOW - needs confirmation if unclear)
   - Asking questions → action: "answer_question"
   - Going back → action: "go_back"
2. IMPORTANT: If the user's message is ambiguous about switching to browse cars flow (e.g., mentions "browse", "search", "find" but could also mean something else in current context), set needs_confirmation: true
2. If selecting service, extract service number or name
3. Generate a natural, helpful response
4. Determine next step

THINK STEP BY STEP:
- What is the user trying to do?
- Did they select a service?
- How should I respond?

Return your analysis as JSON with these exact keys:
{{
    "action": "select_service" | "browse_cars" | "answer_question" | "go_back",
    "extracted_data": {{
        "service_number": number_or_null,
        "service_name": "service_name_or_null"
    }},
    "next_step": "collecting_vehicle_details" | "showing_services",
    "response": "natural response text",
    "update_state": {{
        "service": "service_name_or_null"
    }},
    "needs_confirmation": true_or_false,  # true if action switches flow and intent is unclear
    "confirmation_message": "confirmation_question_or_null",  # Question to ask if needs_confirmation is true
    "reasoning": "brief explanation"
}}"""

    elif current_step == "collecting_vehicle_details":
        system_prompt = f"""You are an intelligent service booking assistant collecting vehicle details.

CURRENT SITUATION:
- Step: Collecting vehicle information
- Selected service: {selected_service}
- Already collected: Make={make or 'Not provided'}, Model={car_model or 'Not provided'}, Year={year or 'Not provided'}, Registration={registration or 'Not provided'}
- Available brands: {', '.join(available_brands) if available_brands else 'None'}

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Extract vehicle information:
   - Make/Brand (must match available brands)
   - Model name
   - Year (4-digit, 1990-current year)
   - Registration number (format: XX##XX####)
2. Determine action:
   - If all vehicle details collected (make, model, year, registration) → action: "collect_service_type"
   - If missing details → action: "collect_vehicle_details", ask for what's missing
3. Generate a natural, helpful response
4. Determine next step

THINK STEP BY STEP:
- What did the user say?
- What information can I extract?
- What's still missing?
- What should I do next?

Return your analysis as JSON with these exact keys:
{{
    "action": "collect_vehicle_details" | "collect_service_type",
    "extracted_data": {{
        "make": "brand_name_or_null",
        "model": "model_name_or_null",
        "year": number_or_null,
        "registration": "registration_number_or_null"
    }},
    "next_step": "collecting_vehicle_details" | "collecting_service_type",
    "response": "natural response text",
    "update_state": {{
        "make": "brand_or_null",
        "model": "model_or_null",
        "year": number_or_null,
        "registration_number": "registration_or_null"
    }},
    "reasoning": "brief explanation"
}}"""

    elif current_step == "collecting_service_type":
        system_prompt = f"""You are an intelligent service booking assistant collecting service type.

CURRENT SITUATION:
- Step: Collecting service type
- Selected service: {selected_service}
- Vehicle: {make} {car_model} ({year})
- Available service types: {', '.join(SERVICE_TYPES)}

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Extract service type from message
   - Must match one of: {', '.join(SERVICE_TYPES)}
2. Determine action:
   - If service type provided → action: "collect_customer_details"
   - If service type missing → action: "collect_service_type", ask for service type
3. Generate a natural, helpful response
4. Determine next step

THINK STEP BY STEP:
- What did the user say?
- What service type can I extract?
- What should I do next?

Return your analysis as JSON with these exact keys:
{{
    "action": "collect_service_type" | "collect_customer_details",
    "extracted_data": {{
        "service_type": "service_type_or_null"
    }},
    "next_step": "collecting_service_type" | "collecting_customer_details",
    "response": "natural response text",
    "update_state": {{
        "service_type": "service_type_or_null"
    }},
    "reasoning": "brief explanation"
}}"""

    elif current_step == "collecting_customer_details":
        system_prompt = f"""You are an intelligent service booking assistant collecting customer details.

CURRENT SITUATION:
- Step: Collecting customer information
- Service: {selected_service}
- Service type: {service_type}
- Vehicle: {make} {car_model} ({year})
- Registration: {registration}
- Already collected: Name={customer_name or 'Not provided'}, Phone={phone_number or 'Not provided'}

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Extract customer information:
   - Name (at least 2 characters)
   - Phone number (10+ digits)
2. Determine action:
   - If all customer details collected (name, phone) → action: "create_booking"
   - If missing details → action: "collect_customer_details", ask for what's missing
3. Generate a natural, helpful response
4. Determine next step

THINK STEP BY STEP:
- What did the user say?
- What information can I extract?
- What's still missing?
- What should I do next?

Return your analysis as JSON with these exact keys:
{{
    "action": "collect_customer_details" | "create_booking",
    "extracted_data": {{
        "name": "name_or_null",
        "phone": "phone_or_null"
    }},
    "next_step": "collecting_customer_details" | "booking_complete",
    "response": "natural response text",
    "update_state": {{
        "customer_name": "name_or_null",
        "phone_number": "phone_or_null"
    }},
    "reasoning": "brief explanation"
}}"""

    else:
        system_prompt = f"""You are an intelligent service booking assistant. Analyze the user's message and determine the appropriate action.

CURRENT SITUATION:
- Step: {current_step}
- Context: {json.dumps(conversation_context, indent=2)}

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
        raise ServiceBookingAnalysisError("Failed to reach Gemini API") from exc
    
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise ServiceBookingAnalysisError(
            f"Gemini API request failed with status {exc.response.status_code}"
        ) from exc
    
    payload = response.json()
    try:
        candidate_text = (
            payload["candidates"][0]["content"]["parts"][0]["text"]
        ).strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise ServiceBookingAnalysisError(
            "Gemini API returned an unexpected response structure"
        ) from exc
    
    try:
        parsed = json.loads(candidate_text)
        return parsed
    except json.JSONDecodeError as exc:
        raise ServiceBookingAnalysisError("Failed to parse Gemini response as JSON") from exc


# Keep old function names for backward compatibility
async def analyze_service_booking_message(
    message: str,
    conversation_context: Dict[str, Any],
    available_brands: list,
    **kwargs
) -> Dict[str, Any]:
    """Legacy function - redirects to process_service_booking_message."""
    result = await process_service_booking_message(
        message=message,
        conversation_context=conversation_context,
        available_brands=available_brands,
        **kwargs
    )
    
    # Convert to old format for backward compatibility
    extracted_data = result.get("extracted_data", {})
    return {
        "extracted_service": extracted_data.get("service_name"),
        "extracted_make": extracted_data.get("make"),
        "extracted_model": extracted_data.get("model"),
        "extracted_year": extracted_data.get("year"),
        "extracted_registration": extracted_data.get("registration"),
        "extracted_service_type": extracted_data.get("service_type"),
        "user_intent": result.get("action", "unknown"),
        "needs_clarification": result.get("action", "").startswith("collect_"),
        "clarification_question": result.get("response") if result.get("action", "").startswith("collect_") else None,
        "confidence": 0.9,
    }


async def generate_service_booking_response(
    message: str,
    conversation_context: Dict[str, Any],
    analysis_result: Dict[str, Any],
    available_brands: list,
    **kwargs
) -> str:
    """Legacy function - now uses the response from process_service_booking_message."""
    if "response" in analysis_result:
        return analysis_result["response"]
    
    result = await process_service_booking_message(
        message=message,
        conversation_context=conversation_context,
        available_brands=available_brands,
        **kwargs
    )
    
    return result.get("response", "I'm here to help you book a service! How can I assist you?")
