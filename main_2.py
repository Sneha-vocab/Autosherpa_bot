"""
Flow testing API that simulates WhatsApp messages without hitting Meta.

Usage: run `uvicorn test_main:app --reload` and POST to /simulate.
"""

from __future__ import annotations

import uuid
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

import main as whatsapp_app
from conversation_state import conversation_manager, ConversationState

app = FastAPI(title="LLM Flow Testing API", version="1.0.0")


class SimulationRequest(BaseModel):
    """Incoming payload for the flow simulator."""

    user_id: str = Field(..., description="Unique identifier (e.g., WhatsApp number)")
    text: str = Field(..., description="Message text to simulate")
    dry_run: bool = Field(
        default=True,
        description="If true, skip the real WhatsApp send call and capture the response instead.",
    )
    preset_flow: Optional[str] = Field(
        default=None,
        description="Optional flow name to seed before processing (browse_car, car_valuation, emi). Only used if explicitly provided.",
    )
    preset_step: Optional[str] = Field(
        default=None,
        description="Optional step value to store in the seeded state. Only used if explicitly provided.",
    )
    preset_data: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional data dictionary to merge into the seeded state. Only used if explicitly provided.",
    )
    prevent_flow_switch: bool = Field(
        default=False,
        description="If true, prevents automatic flow switching to maintain conversation continuity during testing.",
    )


class SimulationResponse(BaseModel):
    """Response payload summarising how the flows behaved."""

    user_id: str
    dry_run: bool
    intent_result: Optional[Dict[str, Any]]
    responses: list[Dict[str, Any]]
    state_before: Optional[Dict[str, Any]]
    state_after: Optional[Dict[str, Any]]
    error: Optional[str]


def _state_to_dict(state: Optional[ConversationState]) -> Optional[Dict[str, Any]]:
    """Convert ConversationState to a serialisable dict."""
    if not state:
        return None
    return {
        "user_id": state.user_id,
        "flow_name": state.flow_name,
        "step": state.step,
        "data": state.data,
        "pending_flow_switch": state.pending_flow_switch,
    }


def _seed_state_from_request(payload: SimulationRequest) -> None:
    """Optionally seed a conversation state before running the simulation.
    
    Only modifies state if preset_flow, preset_step, or preset_data are explicitly provided.
    This ensures existing conversation state is preserved for continuous conversations.
    """
    # Only seed if at least one preset value is explicitly provided
    if payload.preset_flow is not None or payload.preset_step is not None or payload.preset_data is not None:
        existing_state = conversation_manager.get_state(payload.user_id)
        print(f"🔵 [main_2] Seeding state for user {payload.user_id}")
        print(f"  Existing state: flow={existing_state.flow_name if existing_state else 'None'}, step={existing_state.step if existing_state else 'None'}")
        print(f"  Preset values: flow={payload.preset_flow}, step={payload.preset_step}, data={payload.preset_data}")
        
        state = conversation_manager.update_state(
            payload.user_id,
            flow_name=payload.preset_flow,
            step=payload.preset_step,
        )
        if payload.preset_data:
            conversation_manager.update_data(payload.user_id, **payload.preset_data)
        # Ensure pending_flow_switch is cleared unless explicitly set via data
        if state.pending_flow_switch:
            state.pending_flow_switch = None
            conversation_manager.set_state(payload.user_id, state)
        print(f"  New state: flow={state.flow_name}, step={state.step}, data_keys={list(state.data.keys())}")
    else:
        # No preset values provided - preserve existing state for continuous conversation
        existing_state = conversation_manager.get_state(payload.user_id)
        if existing_state:
            print(f"🔵 [main_2] Preserving existing state for user {payload.user_id}: flow={existing_state.flow_name}, step={existing_state.step}")
        else:
            print(f"🔵 [main_2] No existing state for user {payload.user_id} - will be created by flow handler")


@app.post("/simulate", response_model=SimulationResponse)
async def simulate_message(payload: SimulationRequest):
    """
    Simulate a WhatsApp conversation turn without calling the Meta API.

    The endpoint feeds the provided text into the existing process_text_message
    function, capturing the detected intent, state transitions, and the response
    text that would have been sent back to the user.
    """
    user_id = payload.user_id.strip()
    text = payload.text.strip()

    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required")
    if not text:
        raise HTTPException(status_code=400, detail="text is required")

    # Get state before processing (for response tracking)
    state_before = conversation_manager.get_state(user_id)
    print(f"🔵 [main_2] ===== Starting simulation for user {user_id} =====")
    print(f"  State before: {_state_to_dict(state_before)}")
    print(f"  Message: '{text}'")
    
    # Seed state only if preset values are provided (preserves existing state for continuous conversations)
    _seed_state_from_request(payload)

    captured_responses: list[Dict[str, Any]] = []
    intent_capture: Dict[str, Any] = {}
    error_message: Optional[str] = None

    original_send = whatsapp_app.send_whatsapp_message
    original_extract_intent = whatsapp_app.extract_intent

    async def capture_send(to: str, message: str, *args, **kwargs):
        """Capture outbound messages, optionally forwarding to the real sender."""
        captured_responses.append(
            {
                "to": to,
                "message": message,
            }
        )
        if payload.dry_run:
            return {"mock": True}
        return await original_send(to, message, *args, **kwargs)

    async def capture_intent(message_text: str, *args, **kwargs):
        """Capture intent extraction results while delegating to the original function."""
        result = await original_extract_intent(message_text, *args, **kwargs)
        intent_capture["intent"] = result.intent
        intent_capture["summary"] = result.summary
        intent_capture["confidence"] = result.confidence
        intent_capture["entities"] = result.entities
        return result

    whatsapp_app.send_whatsapp_message = capture_send  # type: ignore[assignment]
    whatsapp_app.extract_intent = capture_intent  # type: ignore[assignment]

    try:
        message_id = f"test-{uuid.uuid4().hex[:10]}"
        await whatsapp_app.process_text_message(user_id, text, message_id)
    except Exception as exc:
        error_message = str(exc)
        import traceback
        print(f"❌ [main_2] Error during simulation: {exc}")
        traceback.print_exc()
    finally:
        whatsapp_app.send_whatsapp_message = original_send  # type: ignore[assignment]
        whatsapp_app.extract_intent = original_extract_intent  # type: ignore[assignment]

    state_after = conversation_manager.get_state(user_id)
    
    print(f"🔵 [main_2] ===== Simulation complete for user {user_id} =====")
    print(f"  State after: {_state_to_dict(state_after)}")
    print(f"  Intent: {intent_capture.get('intent') if intent_capture else 'None'}")
    print(f"  Responses captured: {len(captured_responses)}")
    if error_message:
        print(f"  Error: {error_message}")

    return SimulationResponse(
        user_id=user_id,
        dry_run=payload.dry_run,
        intent_result=intent_capture or None,
        responses=captured_responses,
        state_before=_state_to_dict(state_before),
        state_after=_state_to_dict(state_after),
        error=error_message,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8100)