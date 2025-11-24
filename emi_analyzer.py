"""Intelligent message analysis for EMI flow using Gemini LLM with system prompts."""

import os
import json
import httpx
from typing import Optional, Dict, Any
from intent_service import ResponseGenerationError, DEFAULT_GEMINI_MODEL

_API_URL_TEMPLATE = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)


class EMIAnalysisError(RuntimeError):
    """Raised when EMI analysis fails."""


async def process_emi_message(
    message: str,
    conversation_context: Dict[str, Any],
    available_cars: Optional[list] = None,
    *,
    model: Optional[str] = None,
    timeout: float = 15.0,
    client: Optional[httpx.AsyncClient] = None,
) -> Dict[str, Any]:
    """Process user message in EMI flow using system prompts.
    
    Returns:
        {
            "action": str,  # "select_car", "collect_down_payment", "select_tenure", "calculate_emi", etc.
            "extracted_data": dict,  # Extracted car_id, down_payment, tenure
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
        raise EMIAnalysisError("GOOGLE_API_KEY is not configured")
    
    resolved_model = model or os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    url = _API_URL_TEMPLATE.format(model=resolved_model)
    
    # Build comprehensive context
    current_step = conversation_context.get("step", "selecting_car")
    collected_data = conversation_context.get("data", {})
    selected_car = collected_data.get("selected_car")
    down_payment = collected_data.get("down_payment")
    tenure = collected_data.get("tenure")
    
    # Build system prompt based on current step
    if current_step == "selecting_car":
        cars_info = ""
        if available_cars:
            for idx, car in enumerate(available_cars[:10], 1):
                price = car.get('price', 0) / 100000 if car.get('price') else 0
                cars_info += f"{idx}. {car.get('brand', 'N/A')} {car.get('model', 'N/A')} - ₹{price:.2f} Lakh\n"
        
        system_prompt = f"""You are an intelligent car finance assistant helping a customer calculate EMI for a car purchase.

CURRENT SITUATION:
- Step: Selecting car for EMI calculation
- Available cars:
{cars_info if cars_info else 'No cars available - user needs to browse cars first'}

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Understand what the user wants:
   - Selecting a car by number (1, 2, 3, etc.) → action: "select_car"
   - Wanting to browse cars first → action: "browse_cars" (THIS SWITCHES TO A DIFFERENT FLOW - needs confirmation if unclear)
   - Asking questions → action: "answer_question"
2. IMPORTANT: If the user's message is ambiguous about switching to browse cars flow (e.g., mentions "browse", "search", "find" but could also mean something else in current context), set needs_confirmation: true
3. If selecting car, extract car number
4. Generate a natural, helpful response
5. Determine next step

THINK STEP BY STEP:
- What is the user trying to do?
- Is it clear they want to switch to browse cars flow, or could they be asking something else?
- If unclear, we need to confirm before switching
- Did they select a car number?
- How should I respond?

Return your analysis as JSON with these exact keys:
{{
    "action": "select_car" | "browse_cars" | "answer_question",
    "extracted_data": {{
        "car_number": number_or_null
    }},
    "next_step": "down_payment" | "selecting_car",
    "response": "natural response text",
    "update_state": {{
        "selected_car": car_object_or_null
    }},
    "needs_confirmation": true_or_false,  # true if action switches flow and intent is unclear
    "confirmation_message": "confirmation_question_or_null",  # Question to ask if needs_confirmation is true
    "reasoning": "brief explanation"
}}"""

    elif current_step == "down_payment":
        car_info = f"{selected_car.get('brand', 'N/A')} {selected_car.get('model', 'N/A')}" if selected_car else "N/A"
        car_price = selected_car.get('price', 0) if selected_car else 0
        
        system_prompt = f"""You are an intelligent car finance assistant collecting down payment information.

CURRENT SITUATION:
- Step: Collecting down payment
- Selected car: {car_info}
- Car price: ₹{car_price:,.0f}
- Down payment collected: {down_payment or 'Not provided'}

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Extract down payment amount from message
   - Look for patterns like "5 lakh", "500000", "₹5 lakh", "5L"
   - Convert lakhs to rupees (1 lakh = 100000)
   - Extract direct rupee amounts
2. Validate down payment (should be less than car price)
3. Determine action:
   - If down payment provided and valid → action: "collect_tenure"
   - If down payment missing or invalid → action: "collect_down_payment"
4. Generate a natural, helpful response
5. Determine next step

THINK STEP BY STEP:
- What did the user say?
- What down payment amount can I extract?
- Is it valid?
- What should I do next?

Return your analysis as JSON with these exact keys:
{{
    "action": "collect_down_payment" | "collect_tenure",
    "extracted_data": {{
        "down_payment": number_or_null  # in rupees
    }},
    "next_step": "down_payment" | "selecting_tenure",
    "response": "natural response text",
    "update_state": {{
        "down_payment": number_or_null
    }},
    "reasoning": "brief explanation"
}}"""

    elif current_step == "selecting_tenure":
        car_info = f"{selected_car.get('brand', 'N/A')} {selected_car.get('model', 'N/A')}" if selected_car else "N/A"
        car_price = selected_car.get('price', 0) if selected_car else 0
        loan_amount = car_price - (down_payment or 0)
        
        system_prompt = f"""You are an intelligent car finance assistant helping select loan tenure.

CURRENT SITUATION:
- Step: Selecting loan tenure
- Selected car: {car_info}
- Car price: ₹{car_price:,.0f}
- Down payment: ₹{down_payment:,.0f} if down_payment else 'Not set'
- Loan amount: ₹{loan_amount:,.0f}
- Available tenure options: 12, 24, 36, 48, 60, 72 months
- Tenure collected: {tenure or 'Not provided'}

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Extract tenure from message
   - Look for numbers like "12", "24", "36", "48", "60", "72" (months)
   - Or "1 year" = 12 months, "2 years" = 24 months, etc.
   - Must match one of: 12, 24, 36, 48, 60, 72
2. Determine action:
   - If tenure provided and valid → action: "calculate_emi"
   - If tenure missing or invalid → action: "collect_tenure"
3. Generate a natural, helpful response
4. Determine next step

THINK STEP BY STEP:
- What did the user say?
- What tenure can I extract?
- Is it valid?
- What should I do next?

Return your analysis as JSON with these exact keys:
{{
    "action": "collect_tenure" | "calculate_emi",
    "extracted_data": {{
        "tenure": number_or_null  # in months (12, 24, 36, 48, 60, or 72)
    }},
    "next_step": "selecting_tenure" | "showing_emi",
    "response": "natural response text",
    "update_state": {{
        "tenure": number_or_null
    }},
    "reasoning": "brief explanation"
}}"""

    elif current_step == "showing_emi":
        system_prompt = f"""You are an intelligent car finance assistant showing EMI calculation results.

CURRENT SITUATION:
- Step: Showing EMI calculation
- Selected car: {selected_car.get('brand', 'N/A')} {selected_car.get('model', 'N/A')} if selected_car else 'N/A'
- Down payment: ₹{down_payment:,.0f} if down_payment else 'N/A'
- Tenure: {tenure} months if tenure else 'N/A'

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Understand what the user wants:
   - Calculate EMI for another car → action: "calculate_another"
   - Change down payment/tenure → action: "change_parameters"
   - Ask questions → action: "answer_question"
2. Generate a natural, helpful response
3. Determine next step

THINK STEP BY STEP:
- What is the user trying to do?
- How should I respond?

Return your analysis as JSON with these exact keys:
{{
    "action": "calculate_another" | "change_parameters" | "answer_question",
    "extracted_data": {{}},
    "next_step": "selecting_car" | "down_payment" | "showing_emi",
    "response": "natural response text",
    "update_state": {{}},
    "reasoning": "brief explanation"
}}"""

    else:
        system_prompt = f"""You are an intelligent car finance assistant. Analyze the user's message and determine the appropriate action.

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
        raise EMIAnalysisError("Failed to reach Gemini API") from exc
    
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise EMIAnalysisError(
            f"Gemini API request failed with status {exc.response.status_code}"
        ) from exc
    
    payload = response.json()
    try:
        candidate_text = (
            payload["candidates"][0]["content"]["parts"][0]["text"]
        ).strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise EMIAnalysisError(
            "Gemini API returned an unexpected response structure"
        ) from exc
    
    try:
        parsed = json.loads(candidate_text)
        return parsed
    except json.JSONDecodeError as exc:
        raise EMIAnalysisError("Failed to parse Gemini response as JSON") from exc


# Keep old function names for backward compatibility
async def analyze_emi_message(
    message: str,
    conversation_context: Dict[str, Any],
    available_brands: list,
    **kwargs
) -> Dict[str, Any]:
    """Legacy function - redirects to process_emi_message."""
    result = await process_emi_message(
        message=message,
        conversation_context=conversation_context,
        **kwargs
    )
    
    # Convert to old format for backward compatibility
    extracted_data = result.get("extracted_data", {})
    return {
        "extracted_car_id": extracted_data.get("car_number"),
        "extracted_down_payment": extracted_data.get("down_payment"),
        "extracted_tenure": extracted_data.get("tenure"),
        "user_intent": result.get("action", "unknown"),
        "needs_clarification": result.get("action") in ["collect_down_payment", "collect_tenure"],
        "clarification_question": result.get("response") if result.get("action") in ["collect_down_payment", "collect_tenure"] else None,
        "confidence": 0.9,
    }


async def generate_emi_response(
    message: str,
    conversation_context: Dict[str, Any],
    analysis_result: Dict[str, Any],
    available_brands: list,
    **kwargs
) -> str:
    """Legacy function - now uses the response from process_emi_message."""
    if "response" in analysis_result:
        return analysis_result["response"]
    
    result = await process_emi_message(
        message=message,
        conversation_context=conversation_context,
        **kwargs
    )
    
    return result.get("response", "I'm here to help you calculate EMI! How can I assist you?")
