
# app/chatbot_routes.py

import logging

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .rag_service import generate_rag_answer, check_ollama
from .chroma_store import collection, embed_texts, retrieve_documents


# ============================================================
# CONFIGURATION
# ============================================================

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api",
    tags=["Chef Ketchup AI - RAG"]
)


# ============================================================
# MODELE DE REQUETE
# ============================================================

class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=1000
    )

    language: str = Field(
        default="fr",
        max_length=5
    )


# ============================================================
# ENDPOINT PRINCIPAL DU CHATBOT
# ============================================================

@router.post("/chatbot")
async def chatbot(request: ChatRequest):

    question = request.message.strip()

    language = (request.language or "fr").lower().strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Veuillez saisir une question."
        )

    if language not in {"fr", "en", "wo"}:
        language = "fr"

    try:

        # Appel du pipeline RAG
        result = await generate_rag_answer(
            question=question,
            language=language
        )

        return {
            "success": True,
            "answer": result["answer"],
            "language": language,
            "intent": "rag",
            "sources": result.get("sources", []),
            "retrieved_count": result.get(
                "retrieved_count", 0
            )
        }

    except httpx.TimeoutException:

        logger.exception("Timeout Ollama")

        raise HTTPException(
            status_code=504,
            detail=(
                "Le modèle IA met trop de temps à répondre. "
                "Veuillez réessayer."
            )
        )

    except httpx.HTTPStatusError as exc:

        logger.exception("Erreur HTTP Ollama")

        raise HTTPException(
            status_code=502,
            detail=(
                "Le service Ollama a retourné une erreur HTTP "
                f"{exc.response.status_code}."
            )
        )

    except httpx.RequestError:

        logger.exception("Erreur de connexion Ollama")

        raise HTTPException(
            status_code=503,
            detail=(
                "Impossible de joindre le service Ollama. "
                "Vérifiez les variables de connexion."
            )
        )

    except RuntimeError as exc:

        logger.exception("Erreur du pipeline RAG")

        raise HTTPException(
            status_code=503,
            detail=str(exc)
        )

    except Exception:

        logger.exception(
            "Erreur inattendue dans le chatbot"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Une erreur interne est survenue. "
                "Veuillez réessayer plus tard."
            )
        )


# ============================================================
# ETAT GENERAL DU CHATBOT
# ============================================================

@router.get("/chatbot/health")
async def chatbot_health():

    status = {
        "api": "ok",
        "chatbot": "Chez Ketchup AI",
        "chroma_collection": collection.name,
        "chroma_documents": None,
        "ollama": "unknown"
    }

    # Vérification ChromaDB
    try:

        status["chroma_documents"] = collection.count()

        status["chroma"] = (
            "connected"
            if status["chroma_documents"] > 0
            else "connected_but_empty"
        )

    except Exception as exc:

        logger.exception("Erreur ChromaDB")

        status["chroma"] = "unavailable"
        status["chroma_error"] = str(exc)

    # Vérification Ollama
    try:

        data = await check_ollama()

        models = data.get("models", [])

        status["ollama"] = "connected"

        status["ollama_models"] = [
            model.get("name")
            for model in models
        ]

    except Exception as exc:

        logger.exception("Erreur de connexion Ollama")

        status["ollama"] = "unavailable"
        status["ollama_error"] = str(exc)

    return status


# ============================================================
# TEST DE LA RECHERCHE SEMANTIQUE
# ============================================================

@router.get("/chatbot/test-search")
async def test_search(
    q: str = "Quels sont les plats disponibles ?"
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="La question ne peut pas être vide."
        )

    try:

        results = retrieve_documents(
            question=q,
            top_k=5
        )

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
                    "distance": item.get("distance")
                }
                for item in results
            ]
        }

    except Exception:

        logger.exception(
            "Erreur pendant le test de recherche"
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Impossible d'effectuer la recherche "
                "dans ChromaDB. Vérifiez les embeddings."
            )
        )


# ============================================================
# TEST DE LA CONNEXION EMBEDDINGS
# ============================================================

@router.get("/chatbot/test-embeddings")
async def test_embeddings():

    try:

        vectors = embed_texts([
            "Chez Ketchup est un restaurant à Dakar."
        ])

        return {
            "success": True,
            "embedding_model": "configured_in_environment",
            "embedding_dimension": len(vectors[0]),
            "embedding_count": len(vectors)
        }

    except Exception:

        logger.exception(
            "Erreur pendant le test des embeddings"
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Impossible de générer les embeddings. "
                "Vérifiez EMBEDDING_BASE_URL, "
                "EMBEDDING_MODEL et EMBEDDING_API_KEY."
            )
        )
