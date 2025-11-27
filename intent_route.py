from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import uvicorn
from intent_service import extract_intent

app = FastAPI(
    title="Intent Extraction API",
    version="1.0.0",
)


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

    # Convert domain model → response model
    return IntentResponse(
        intent=result.intent,
        confidence=result.confidence,
        metadata=getattr(result, "metadata", None),
    )

if __name__ == "__main__":
    uvicorn.run(app, port=8002)