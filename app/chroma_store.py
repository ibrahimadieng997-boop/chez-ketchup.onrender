
# app/chroma_store.py

import os
import httpx
import chromadb

CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_db")
CHROMA_COLLECTION = os.getenv(
    "CHROMA_COLLECTION",
    "chez_ketchup_menu_remote_v1"
)

EMBEDDING_BASE_URL = os.getenv(
    "EMBEDDING_BASE_URL",
    "http://localhost:11434"
).rstrip("/")

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "embeddinggemma"
)

EMBEDDING_API_KEY = os.getenv("EMBEDDING_API_KEY", "")
EMBEDDING_TIMEOUT = float(os.getenv("EMBEDDING_TIMEOUT", "60"))


def embedding_endpoint():
    """Construit l'URL de l'API Ollama Embed."""
    base = EMBEDDING_BASE_URL

    if not base.endswith("/api"):
        base += "/api"

    return f"{base}/embed"


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Génère des embeddings avec Ollama à distance.
    Aucun modèle Sentence Transformers n'est chargé sur Render.
    """
    if not texts:
        return []

    headers = {"Content-Type": "application/json"}

    if EMBEDDING_API_KEY:
        headers["Authorization"] = f"Bearer {EMBEDDING_API_KEY}"

    payload = {
        "model": EMBEDDING_MODEL,
        "input": texts
    }

    try:
        with httpx.Client(timeout=EMBEDDING_TIMEOUT) as client:
            response = client.post(
                embedding_endpoint(),
                json=payload,
                headers=headers
            )

            response.raise_for_status()
            data = response.json()

        embeddings = data.get("embeddings")

        if not embeddings or len(embeddings) != len(texts):
            raise ValueError(
                "Réponse invalide du service d'embeddings Ollama."
            )

        return embeddings

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"Erreur API embeddings : HTTP {exc.response.status_code} - "
            f"{exc.response.text[:500]}"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            f"Impossible de joindre le service embeddings : {exc}"
        ) from exc


# Client ChromaDB
client = chromadb.PersistentClient(path=CHROMA_PATH)

# Important : aucune fonction d'embedding locale.
# Les vecteurs sont fournis explicitement.
collection = client.get_or_create_collection(
    name=CHROMA_COLLECTION,
    metadata={"hnsw:space": "cosine"}
)


def retrieve_documents(question: str, top_k: int = 5):
    """Recherche sémantique avec embeddings distants."""

    count = collection.count()

    if count == 0:
        return []

    query_embedding = embed_texts([question])[0]

    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, count),
        include=["documents", "metadatas", "distances"]
    )

    docs = result.get("documents", [[]])[0]
    metas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]

    return [
        {
            "document": doc,
            "metadata": meta or {},
            "distance": float(distance)
        }
        for doc, meta, distance in zip(docs, metas, distances)
    ]


def menu_items():
    """Retourne les entrées du menu."""

    result = collection.get(
        where={"document_type": "menu_item"},
        include=["documents", "metadatas"]
    )

    return [
        {
            "document": doc,
            "metadata": meta or {}
        }
        for doc, meta in zip(
            result.get("documents") or [],
            result.get("metadatas") or []
        )
    ]


def add_documents(
    ids: list[str],
    documents: list[str],
    metadatas: list[dict]
):
    """Indexe les documents avec le même modèle distant."""

    if not documents:
        return

    embeddings = embed_texts(documents)

    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings
    )
