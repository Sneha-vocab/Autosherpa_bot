from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import uvicorn
from intent_service import extract_intent
from browse_car_flow import handle_browse_car_flow
from car_valuation_flow import handle_car_valuation_flow

from fastapi.middleware.cors import CORSMiddleware



app = FastAPI(
    title="Intent Extraction API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # allow all origins (or restrict later)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


BASE_CONFIDENCE_THRESHOLD = 0.5
ACTIVE_FLOW_THRESHOLD = 0.75  # Higher threshold when already in a flow
# --- Request / Response Schemas ---

class IntentRequest(BaseModel):
    message_text: str
    model: Optional[str] = None
    timeout: float = 12.0


class IntentResponse(BaseModel):
    # This mirrors the IntentResult structure.
    # Modify fields if your IntentResult differs.
    intent: str
    confidence: float
    metadata: Optional[dict] = None
    response_from_flow: Optional[str] = None


# --- API Route ---

@app.post("/extract-intent", response_model=IntentResponse)
async def extract_intent_api(req: IntentRequest):
    """
    Wraps the extract_intent() async function into an HTTP API.
    """
    try:
        print (f"🔵 [extract_intent_api] Received request: {req}")
        result = await extract_intent(
            message_text=req.message_text,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Unexpected server error")
    
    intent = result.intent if result else "unknown"
    confidence  = result.confidence if result else 0.0
    response_text = None
    print(f"🔵 [extract_intent_api] Extracted intent: {intent} with confidence {result.confidence if result else 'N/A'}")
    if intent == "unknown":
        raise HTTPException(status_code=404, detail="Intent could not be determined")
    elif intent =="browse_car":
        print(f"🔵 [extract_intent_api] Handling 'browse_car' flow for message: '{req.message_text}'")
        response_text = await handle_browse_car_flow(message = req.message_text)
    elif intent == "car_valuation":
        response_text = await handle_car_valuation_flow(message = req.message_text)
        print(f"🔵 [extract_intent_api] Handling 'car_valuation' flow for message: '{req.message_text}'")




    # Convert domain model → response model
    return IntentResponse(
        intent=result.intent,
        confidence=result.confidence,
        metadata=getattr(result, "metadata", None),
        response_from_flow=response_text
    )


if __name__ == "__main__":
    uvicorn.run(app, port=8003)