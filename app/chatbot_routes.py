"""
Routes API du chatbot Chef Ketchup AI.
"""

import logging

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .rag_service import generate_rag_answer, check_ollama
from .chroma_store import collection, embed_texts, retrieve_documents

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api",
    tags=["Chef Ketchup AI - RAG"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    # auto permet de détecter la langue si le client ne la choisit pas.
    # Les valeurs explicites fr/en/wo restent prioritaires.
    language: str = Field(default="auto", max_length=10)


@router.post("/chatbot")
async def chatbot(request: ChatRequest):
    question = request.message.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Veuillez saisir une question.",
        )

    language = (request.language or "auto").lower().strip()
    if language not in {"auto", "automatic", "detect", "fr", "en", "wo"}:
        language = "auto"

    try:
        result = await generate_rag_answer(
            question=question,
            language=language,
        )

        return {
            "success": True,
            "answer": result.get("answer", ""),
            "language": result.get("language", language),
            "intent": "rag",
            "sources": result.get("sources", []),
            "retrieved_count": result.get("retrieved_count", 0),
        }

    except httpx.TimeoutException:
        logger.exception("Timeout pendant l'appel au service Gemini")
        raise HTTPException(
            status_code=504,
            detail="Le modèle IA met trop de temps à répondre. Veuillez réessayer.",
        )

    except httpx.HTTPStatusError as exc:
        logger.exception("Erreur HTTP Gemini")
        raise HTTPException(
            status_code=502,
            detail=f"Le service IA a retourné une erreur HTTP {exc.response.status_code}.",
        )

    except httpx.RequestError:
        logger.exception("Erreur de connexion au service Gemini")
        raise HTTPException(
            status_code=503,
            detail="Impossible de joindre le service IA. Veuillez réessayer.",
        )

    except RuntimeError as exc:
        logger.exception("Erreur du pipeline RAG")
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        )

    except Exception:
        logger.exception("Erreur inattendue dans le chatbot")
        raise HTTPException(
            status_code=500,
            detail="Une erreur interne est survenue. Veuillez réessayer plus tard.",
        )


@router.get("/chatbot/health")
async def chatbot_health():
    status = {
        "api": "ok",
        "chatbot": "Chez Ketchup AI",
        "chroma_collection": collection.name,
        "chroma_documents": None,
        "chroma": "unknown",
        "gemini": "unknown",
        # Clé conservée pour compatibilité avec une interface existante.
        "ollama": "not_used",
    }

    try:
        count = collection.count()
        status["chroma_documents"] = count
        status["chroma"] = "connected" if count > 0 else "connected_but_empty"
    except Exception as exc:
        logger.exception("Erreur ChromaDB")
        status["chroma"] = "unavailable"
        status["chroma_error"] = str(exc)

    try:
        data = await check_ollama()
        status["gemini"] = "connected"
        status["gemini_model"] = data["models"][0]["name"]
    except Exception as exc:
        logger.exception("Erreur de configuration Gemini")
        status["gemini"] = "unavailable"
        status["gemini_error"] = str(exc)

    return status


@router.get("/chatbot/test-search")
async def test_search(q: str = "Quels sont les plats disponibles ?"):
    if not q.strip():
        raise HTTPException(
            status_code=400,
            detail="La question ne peut pas être vide.",
        )

    try:
        results = retrieve_documents(question=q, top_k=5)
        return {
            "success": True,
            "question": q,
            "collection": collection.name,
            "total_documents": collection.count(),
            "results_count": len(results),
            "results": [
                {
                    "document": item.get("document"),
                    "metadata": item.get("metadata"),
                    "distance": item.get("distance"),
                }
                for item in results
            ],
        }
    except Exception:
        logger.exception("Erreur pendant le test de recherche")
        raise HTTPException(
            status_code=503,
            detail="Impossible d'effectuer la recherche dans ChromaDB. Vérifiez les embeddings.",
        )


@router.get("/chatbot/test-embeddings")
async def test_embeddings():
    try:
        vectors = embed_texts(["Chez Ketchup est un restaurant à Dakar."])
        if not vectors or not vectors[0]:
            raise RuntimeError("Aucun vecteur n'a été généré.")

        return {
            "success": True,
            "embedding_model": "configured_in_environment",
            "embedding_dimension": len(vectors[0]),
            "embedding_count": len(vectors),
        }
    except Exception:
        logger.exception("Erreur pendant le test des embeddings")
        raise HTTPException(
            status_code=503,
            detail="Impossible de générer les embeddings. Vérifiez GEMINI_API_KEY et la configuration des embeddings.",
        )
