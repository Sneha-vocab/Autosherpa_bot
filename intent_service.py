"""Utility for extracting user intent using Google's Gemini LLM."""

from __future__ import annotations

import asyncio
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, Optional

import httpx

DEFAULT_GEMINI_MODEL = "gemini-2.0-flash"
_API_URL_TEMPLATE = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)


class IntentExtractionError(RuntimeError):
    """Raised when the Gemini API call fails or returns an unexpected response."""


class ResponseGenerationError(RuntimeError):
    """Raised when response generation fails."""


@dataclass
class IntentResult:
    intent: str
    summary: str
    confidence: float
    entities: Dict[str, Any]

    @classmethod
    def from_payload(cls, payload: Dict[str, Any]) -> "IntentResult":
        raw_confidence = payload.get("confidence", 0.0)
        try:
            numeric_confidence = float(raw_confidence)
        except (TypeError, ValueError):
            numeric_confidence = 0.0

        clamped_confidence = max(0.0, min(1.0, numeric_confidence))

        return cls(
            intent=payload.get("intent", "unknown"),
            summary=payload.get("summary", ""),
            confidence=clamped_confidence,
            entities=payload.get("entities", {}) or {},
        )


async def extract_intent(
    message_text: str,
    *,
    model: Optional[str] = None,
    timeout: float = 12.0,
    client: Optional[httpx.AsyncClient] = None,
) -> IntentResult:
    """Extract intent for the provided message text using Gemini.

    Args:
        message_text: The raw user message.
        model: Optional override for the Gemini model name.
        timeout: Request timeout in seconds.
        client: Optional shared ``httpx.AsyncClient``.

    Returns:
        IntentResult describing the detected intent.

    Raises:
        ValueError: If ``message_text`` is empty.
        IntentExtractionError: If the Gemini API call fails.
    """
    print(f"🔵 [intent_extractor] Extracting intent for message: '{message_text}'")
    if not message_text or not message_text.strip():
        print(f"🔴 [intent_extractor] Error: Empty message text")
        raise ValueError("Message text must be a non-empty string")

    api_key = "AIzaSyAXAbZupG0XawzVNmPk_7Qr16V6Yc713pA"
    print(f"🔵 [intent_extractor] Using API key: {'set' if api_key else 'not set'}")
    if not api_key:
        print(f"🔴 [intent_extractor] Error: GOOGLE_API_KEY is not configured")
        raise IntentExtractionError("GOOGLE_API_KEY is not configured")

    resolved_model =  DEFAULT_GEMINI_MODEL
    url = _API_URL_TEMPLATE.format(model=resolved_model)
    print(f"🔵 [intent_extractor] Using model: {resolved_model}")
    print(f"🔵 [intent_extractor] API URL: {url}")

    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": _build_prompt(message_text.strip()),
                    }
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.2,
            "topP": 0.9,
            "topK": 32,
            "responseMimeType": "application/json",
        },
    }
    print(f"🔵 [intent_extractor] Payload: {json.dumps(payload, indent=2)}")
    request_context = {
        "method": "POST",
        "url": url,
        "params": {"key": api_key},
        "headers": {"Content-Type": "application/json"},
        "json": payload,
        "timeout": timeout,
    }
    print(f"🔵 [intent_extractor] Request context: {request_context}")
    try:
        if client:
            response = await client.request(**request_context)
        else:
            async with httpx.AsyncClient() as local_client:
                response = await local_client.request(**request_context)
    except httpx.RequestError as exc:
        raise IntentExtractionError("Failed to reach Gemini API") from exc

    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise IntentExtractionError(
            f"Gemini API request failed with status {exc.response.status_code}"
        ) from exc

    payload = response.json()
    try:
        candidate_text = (
            payload["candidates"][0]["content"]["parts"][0]["text"]
        )
    except (KeyError, IndexError, TypeError) as exc:
        raise IntentExtractionError(
            "Gemini API returned an unexpected response structure"
        ) from exc

    try:
        parsed = json.loads(candidate_text)
    except json.JSONDecodeError as exc:
        raise IntentExtractionError("Failed to parse Gemini response as JSON") from exc

    return IntentResult.from_payload(parsed)


def _build_prompt(message: str) -> str:
    return (
        "You are an intelligent intent understanding system for a car dealership chatbot. "
        "Your role is to deeply understand what the user wants, regardless of how they phrase it, "
        "and determine the appropriate action. You must understand context, intent, and meaning, "
        "not just keywords.\n\n"
        "Available flows:\n"
        "1. browse_car - User wants to browse/search for used cars to purchase. "
        "   Examples: 'I want to buy a car', 'show me cars', 'looking for a vehicle', "
        "'I need a car', 'find me a car', 'what cars do you have', 'car options', "
        "'I'm interested in purchasing', 'help me find a car', 'car shopping', "
        "'want to see available cars', 'car inventory', 'search cars', 'browse inventory'\n"
        "2. car_valuation - User wants to know the value/price/worth of their car. "
        "   Examples: 'how much is my car worth', 'what's the value', 'car price', "
        "'resale value', 'estimate my car', 'appraise my vehicle', 'how much can I sell for', "
        "'car worth', 'valuation', 'price estimate', 'what's it worth'\n"
        "3. emi - User wants to calculate EMI/loan/financing for a car. "
        "   Examples: 'calculate EMI', 'loan options', 'monthly payment', 'financing', "
        "'installment plan', 'down payment', 'loan calculator', 'EMI calculator', "
        "'payment plan', 'finance options', 'monthly EMI', 'loan details'\n"
        "4. about_us - User wants to know about the company, its story, achievements, locations, services, team, or history. "
        "   Examples: 'tell me about the company', 'about us', 'company information', 'who are you', "
        "'what is your company', 'company story', 'company history', 'achievements', 'awards', "
        "'locations', 'branches', 'services offered', 'contact information', 'team', "
        "'i want to know about the company', 'achievements of the company', 'company details'\n"
        "5. general - General car-related questions, information requests, or out-of-context queries\n\n"
        "CRITICAL INSTRUCTIONS:\n"
        "- Understand the USER'S INTENT, not just keywords\n"
        "- Consider context and meaning, not literal word matching\n"
        "- Handle variations, slang, informal language, and different phrasings\n"
        "- If user says something like 'I want a car' or 'need a vehicle', it's browse_car\n"
        "- If user asks about their car's value/price, it's car_valuation\n"
        "- If user mentions payments, loans, EMI, financing, it's emi\n"
        "- If user asks about the company, its story, achievements, locations, services, or wants to know 'about us', it's about_us\n"
        "- Be smart about understanding what the user really wants\n\n"
        "Think step by step:\n"
        "1. What is the user REALLY trying to accomplish? (not just what words they used)\n"
        "2. What is their underlying goal or need?\n"
        "3. Which flow best matches their actual intent?\n"
        "4. What key information can you extract from their message?\n"
        "5. How confident are you in your assessment?\n\n"
        "Return your analysis as JSON with these exact keys:\n"
        "- intent: The flow name (browse_car, car_valuation, emi, about_us, or general)\n"
        "- summary: A clear one-sentence summary of what the user wants\n"
        "- confidence: A float between 0.0 and 1.0 indicating your confidence\n"
        "- entities: An object with extracted information (brand, model, budget, etc.)\n"
        "- reasoning: A brief explanation of why you chose this intent\n\n"
        f"User message: {message}\n\n"
        "Think carefully about the user's actual intent and provide your analysis:"
    )


def extract_intent_sync(message_text: str, **kwargs: Any) -> IntentResult:
    """Convenience wrapper for synchronous contexts."""

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(extract_intent(message_text, **kwargs))
    else:
        if loop.is_running():
            raise IntentExtractionError(
                "Cannot call extract_intent_sync from a running event loop"
            )
        return loop.run_until_complete(extract_intent(message_text, **kwargs))


def is_car_related(intent_result: IntentResult, original_message: str) -> bool:
    """Determine if the intent is car-related or out-of-context.
    
    Args:
        intent_result: The extracted intent result.
        original_message: The original user message.
    
    Returns:
        True if car-related, False if out-of-context.
    """
    # Car-related keywords
    car_keywords = [
        "car", "vehicle", "automobile", "auto", "truck", "suv", "sedan",
        "engine", "transmission", "brake", "tire", "wheel", "battery",
        "oil", "maintenance", "repair", "service", "mechanic", "garage",
        "mileage", "fuel", "gas", "petrol", "diesel", "electric", "hybrid",
        "insurance", "registration", "license", "driving", "road", "highway",
        "accident", "collision", "claim", "quote", "price", "cost", "buy",
        "sell", "trade", "lease", "finance", "loan", "warranty", "recall"
    ]
    
    # Check intent name
    intent_lower = intent_result.intent.lower()
    if any(keyword in intent_lower for keyword in car_keywords):
        return True
    
    # Check summary
    summary_lower = intent_result.summary.lower()
    if any(keyword in summary_lower for keyword in car_keywords):
        return True
    
    # Check original message
    message_lower = original_message.lower()
    if any(keyword in message_lower for keyword in car_keywords):
        return True
    
    # Check entities
    entities_str = str(intent_result.entities).lower()
    if any(keyword in entities_str for keyword in car_keywords):
        return True
    
    return False


async def generate_response(
    original_message: str,
    intent_result: IntentResult,
    is_car_related: bool,
    *,
    model: Optional[str] = None,
    timeout: float = 12.0,
    client: Optional[httpx.AsyncClient] = None,
) -> str:
    """Generate a human-like response based on intent and context.
    
    Args:
        original_message: The original user message.
        intent_result: The extracted intent result.
        is_car_related: Whether the query is car-related.
        model: Optional override for the Gemini model name.
        timeout: Request timeout in seconds.
        client: Optional shared httpx.AsyncClient.
    
    Returns:
        A human-like response string.
    
    Raises:
        ResponseGenerationError: If response generation fails.
    """
    api_key = "AIzaSyAXAbZupG0XawzVNmPk_7Qr16V6Yc713pA"
    if not api_key:
        raise ResponseGenerationError("GOOGLE_API_KEY is not configured")
    
    resolved_model =  DEFAULT_GEMINI_MODEL
    url = _API_URL_TEMPLATE.format(model=resolved_model)
    
    # Build context-aware prompt
    if is_car_related:
        system_prompt = (
            "You are a helpful and friendly car service assistant. "
            "The user has asked a car-related question. Provide a warm, "
            "professional, and helpful response. Be conversational and human-like. "
            "If you need more information, ask follow-up questions naturally. "
            "Keep responses concise (10-15 words max)."
        )
    else:
        system_prompt = (
            "You are a helpful and friendly car service assistant.\n\n"
            "If the user asks something unrelated to cars, start with a casual greeting, "
            "acknowledge what they said, show quick empathy, and guide them toward car topics "
            "without saying you cannot help. Keep the whole reply to 10-15 natural words.\n\n"
            "Friendly redirection examples (paraphrase them, do not exceed the word limit):\n"
            "- \"Hi there! Glad to chat—ask me about browsing used cars or valuations.\"\n"
            "- \"Hey! Happy to help with car valuation, servicing, or finding rides.\"\n"
            "- \"Hi! Let's talk car servicing, valuations, or browsing used inventory.\"\n\n"
            "Mention concrete services like browsing used cars, car valuation, or servicing."
        )
    
    prompt = (
        f"{system_prompt}\n\n"
        f"User's message: {original_message}\n"
        f"Detected intent: {intent_result.intent}\n"
        f"Intent summary: {intent_result.summary}\n"
        f"Confidence: {intent_result.confidence:.2f}\n"
    )
    
    if intent_result.entities:
        prompt += f"Extracted entities: {intent_result.entities}\n"
    
    prompt += "\nGenerate a natural, human-like response:"
    
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": prompt}]
            }
        ],
        "generationConfig": {
            "temperature": 0.7,  # More creative for natural responses
            "topP": 0.95,
            "topK": 40,
            "maxOutputTokens": 200,  # Keep responses concise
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
        raise ResponseGenerationError("Failed to reach Gemini API") from exc
    
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise ResponseGenerationError(
            f"Gemini API request failed with status {exc.response.status_code}"
        ) from exc
    
    payload = response.json()
    try:
        generated_text = (
            payload["candidates"][0]["content"]["parts"][0]["text"]
        ).strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise ResponseGenerationError(
            "Gemini API returned an unexpected response structure"
        ) from exc
    
    return generated_text
