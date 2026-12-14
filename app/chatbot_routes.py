# app/chatbot_routes.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import httpx

from .rag_service import generate_rag_answer, check_ollama
from .chroma_store import collection

router = APIRouter(prefix="/api", tags=["Chef Ketchup AI - RAG"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    language: str = Field(default="fr", max_length=5)


@router.post("/chatbot")
async def chatbot(request: ChatRequest):
    language = (request.language or "fr").lower().strip()
    if language not in {"fr", "en", "wo"}:
        language = "fr"

    try:
        result = await generate_rag_answer(request.message.strip(), language)
        return {
            "answer": result["answer"],
            "language": language,
            "intent": "rag",
            "sources": result["sources"],
            "retrieved_count": result["retrieved_count"]
        }
    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail=(
                "Le service Ollama est inaccessible. Vérifiez OLLAMA_BASE_URL "
                "et assurez-vous que le serveur Ollama est joignable depuis Render."
            )
        )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Ollama a retourné une erreur HTTP {exc.response.status_code}."
        )
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Le modèle Ollama met trop de temps à répondre. Réessayez."
        )


@router.get("/chatbot/health")
async def chatbot_health():
    status = {
        "api": "ok",
        "chroma_collection": collection.name,
        "chroma_documents": collection.count(),
        "ollama": "unknown"
    }
    try:
        data = await check_ollama()
        names = [model.get("name") for model in data.get("models", [])]
        status["ollama"] = "connected"
        status["ollama_models"] = names
    except Exception as exc:
        status["ollama"] = "unavailable"
        status["ollama_error"] = str(exc)
    return status
