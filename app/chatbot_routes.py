"""
Routes API légères pour Chef Ketchup AI.
Aucune dépendance à ChromaDB ou aux embeddings.
"""

import logging

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .rag_service import generate_rag_answer, check_ollama

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Chef Ketchup AI"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    language: str = Field(default="auto", max_length=10)


@router.post("/chatbot")
async def chatbot(request: ChatRequest):
    question = request.message.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Veuillez saisir une question.")

    language = (request.language or "auto").lower().strip()
    if language not in {"auto", "automatic", "detect", "fr", "en", "wo"}:
        language = "auto"

    try:
        result = await generate_rag_answer(question, language)
        return {
            "success": True,
            "answer": result.get("answer", ""),
            "language": result.get("language", language),
            "intent": "sql_gemini_light",
            "sources": result.get("sources", []),
            "retrieved_count": result.get("retrieved_count", 0),
        }
    except httpx.TimeoutException:
        logger.exception("Timeout Gemini")
        raise HTTPException(status_code=504, detail="Le modèle IA met trop de temps à répondre. Réessayez.")
    except httpx.HTTPStatusError as exc:
        logger.exception("Erreur HTTP Gemini")
        raise HTTPException(status_code=502, detail=f"Gemini a retourné une erreur HTTP {exc.response.status_code}.")
    except httpx.RequestError:
        logger.exception("Connexion Gemini impossible")
        raise HTTPException(status_code=503, detail="Impossible de joindre Gemini. Réessayez.")
    except RuntimeError as exc:
        logger.exception("Erreur chatbot")
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception:
        logger.exception("Erreur inattendue chatbot")
        raise HTTPException(status_code=500, detail="Une erreur interne est survenue.")


@router.get("/chatbot/health")
async def chatbot_health():
    status = {
        "api": "ok",
        "chatbot": "Chez Ketchup AI",
        "mode": "light_sql_gemini",
        "chroma": "not_used",
        "embeddings": "not_used",
        "gemini": "configured" if __import__("os").getenv("GEMINI_API_KEY") else "missing_api_key",
    }
    try:
        data = await check_ollama()
        status["gemini"] = "configured"
        status["gemini_model"] = data["models"][0]["name"]
    except Exception as exc:
        status["gemini"] = "unavailable"
        status["gemini_error"] = str(exc)[:300]
    return status
