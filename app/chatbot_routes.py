from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .chef_ketchup_ai import ask_ai

router = APIRouter(prefix="/api", tags=["Chef Ketchup AI"])

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    language: str = Field(default="français")

class ChatResponse(BaseModel):
    reply: str

@router.post("/chatbot", response_model=ChatResponse)
def chatbot_endpoint(payload: ChatRequest):
    try:
        reply = ask_ai(payload.message, payload.language)
        return ChatResponse(reply=reply)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        # Ne pas exposer les secrets ni les détails internes au navigateur.
        raise HTTPException(
            status_code=503,
            detail="Chef Ketchup AI est momentanément indisponible. Réessayez dans quelques instants."
        )
