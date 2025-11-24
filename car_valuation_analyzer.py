"""Intelligent message analysis for car valuation flow using Gemini LLM with system prompts."""

import os
import json
import httpx
from typing import Optional, Dict, Any
from intent_service import ResponseGenerationError, DEFAULT_GEMINI_MODEL

_API_URL_TEMPLATE = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)


class CarValuationAnalysisError(RuntimeError):
    """Raised when car valuation analysis fails."""


async def process_valuation_message(
    message: str,
    conversation_context: Dict[str, Any],
    available_brands: list,
    available_fuel_types: list,
    *,
    model: Optional[str] = None,
    timeout: float = 15.0,
    client: Optional[httpx.AsyncClient] = None,
) -> Dict[str, Any]:
    """Process user message in car valuation flow using system prompts.
    
    Returns:
        {
            "action": str,  # "collect_info", "calculate_valuation", "reset_criteria", etc.
            "extracted_data": dict,  # Extracted brand, model, year, fuel_type, condition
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
        raise CarValuationAnalysisError("GOOGLE_API_KEY is not configured")
    
    resolved_model = model or os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    url = _API_URL_TEMPLATE.format(model=resolved_model)
    
    # Build comprehensive context
    current_step = conversation_context.get("step", "collecting_info")
    collected_data = conversation_context.get("data", {})
    collected_brand = collected_data.get("brand")
    collected_model = collected_data.get("model")
    collected_year = collected_data.get("year")
    collected_fuel_type = collected_data.get("fuel_type")
    collected_condition = collected_data.get("condition")
    
    # Build system prompt based on current step
    if current_step == "collecting_info":
        system_prompt = f"""You are an intelligent car valuation assistant helping a customer get their car valued.
You need to understand what the user wants and guide them through the process.

CURRENT SITUATION:
- Step: Collecting car information (Brand, Model, Year, Fuel Type, Condition)
- Already collected: Brand={collected_brand or 'Not provided'}, Model={collected_model or 'Not provided'}, Year={collected_year or 'Not provided'}, Fuel Type={collected_fuel_type or 'Not provided'}, Condition={collected_condition or 'Not provided'}
- Available brands in database: {', '.join(available_brands) if available_brands else 'None'}
- Available fuel types: {', '.join(available_fuel_types) if available_fuel_types else 'None'}

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Understand what information the user provided (brand, model, year, fuel type, condition)
2. Match brand/fuel_type to available options (case-insensitive)
3. Extract year as 4-digit number (1990-current year)
4. Extract condition (excellent, very good, good, average, fair, poor)
5. Determine what action to take:
   - If all info collected (brand, model, year, fuel_type, condition) → action: "calculate_valuation"
   - If missing info → action: "collect_info", ask for what's missing
   - If user wants to change/restart → action: "reset_criteria"
6. Generate a natural, friendly response
7. Determine next step and state updates

THINK STEP BY STEP:
- What did the user say?
- What information can I extract?
- What's still missing?
- What should I do next?
- How should I respond naturally?

Return your analysis as JSON with these exact keys:
{{
    "action": "collect_info" | "calculate_valuation" | "reset_criteria",
    "extracted_data": {{
        "brand": "brand_name_or_null",
        "model": "model_name_or_null",
        "year": number_or_null,
        "fuel_type": "fuel_type_or_null",
        "condition": "condition_or_null"
    }},
    "next_step": "collecting_info" | "showing_valuation",
    "response": "natural response text to send to user",
    "update_state": {{
        "brand": "brand_or_null",
        "model": "model_or_null",
        "year": number_or_null,
        "fuel_type": "fuel_type_or_null",
        "condition": "condition_or_null"
    }},
    "reasoning": "brief explanation of your decision"
}}"""

    elif current_step == "showing_valuation":
        valuation_result = collected_data.get("valuation_result")
        system_prompt = f"""You are an intelligent car valuation assistant showing valuation results.

CURRENT SITUATION:
- Step: Showing valuation result
- Valuation shown for: {collected_brand} {collected_model} ({collected_year})
- Valuation result: {json.dumps(valuation_result, indent=2) if valuation_result else 'Not available'}

USER'S MESSAGE: "{message}"

YOUR TASK:
1. Understand what the user wants:
   - Value another car → action: "value_another"
   - Ask questions → action: "answer_question"
   - Change criteria → action: "reset_criteria"
2. Generate a natural, helpful response
3. Determine next step

THINK STEP BY STEP:
- What is the user trying to do?
- How should I respond?

Return your analysis as JSON with these exact keys:
{{
    "action": "value_another" | "answer_question" | "reset_criteria",
    "extracted_data": {{}},
    "next_step": "collecting_info" | "showing_valuation",
    "response": "natural response text",
    "update_state": {{}},
    "reasoning": "brief explanation"
}}"""

    else:
        system_prompt = f"""You are an intelligent car valuation assistant. Analyze the user's message and determine the appropriate action.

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
        raise CarValuationAnalysisError("Failed to reach Gemini API") from exc
    
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise CarValuationAnalysisError(
            f"Gemini API request failed with status {exc.response.status_code}"
        ) from exc
    
    payload = response.json()
    try:
        candidate_text = (
            payload["candidates"][0]["content"]["parts"][0]["text"]
        ).strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise CarValuationAnalysisError(
            "Gemini API returned an unexpected response structure"
        ) from exc
    
    try:
        parsed = json.loads(candidate_text)
        return parsed
    except json.JSONDecodeError as exc:
        raise CarValuationAnalysisError("Failed to parse Gemini response as JSON") from exc


# Keep old function names for backward compatibility
async def analyze_valuation_message(
    message: str,
    conversation_context: Dict[str, Any],
    available_brands: list,
    available_fuel_types: list,
    **kwargs
) -> Dict[str, Any]:
    """Legacy function - redirects to process_valuation_message."""
    result = await process_valuation_message(
        message=message,
        conversation_context=conversation_context,
        available_brands=available_brands,
        available_fuel_types=available_fuel_types,
        **kwargs
    )
    
    # Convert to old format for backward compatibility
    extracted_data = result.get("extracted_data", {})
    return {
        "extracted_brand": extracted_data.get("brand"),
        "extracted_model": extracted_data.get("model"),
        "extracted_year": extracted_data.get("year"),
        "extracted_fuel_type": extracted_data.get("fuel_type"),
        "extracted_condition": extracted_data.get("condition"),
        "user_intent": result.get("action", "unknown"),
        "needs_clarification": result.get("action") == "collect_info",
        "clarification_question": result.get("response") if result.get("action") == "collect_info" else None,
        "confidence": 0.9,
    }


async def generate_valuation_response(
    message: str,
    conversation_context: Dict[str, Any],
    analysis_result: Dict[str, Any],
    available_brands: list,
    available_fuel_types: list,
    **kwargs
) -> str:
    """Legacy function - now uses the response from process_valuation_message."""
    if "response" in analysis_result:
        return analysis_result["response"]
    
    result = await process_valuation_message(
        message=message,
        conversation_context=conversation_context,
        available_brands=available_brands,
        available_fuel_types=available_fuel_types,
        **kwargs
    )
    
    return result.get("response", "I'm here to help you value your car! How can I assist you?")
