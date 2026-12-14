
# app/chroma_store.py

import os
from pathlib import Path

import chromadb
import httpx


# =====================================================
# 1. CONFIGURATION
# =====================================================

ROOT_DIR = Path(__file__).resolve().parent.parent

CHROMA_PATH = os.getenv(
    "CHROMA_PATH",
    str(ROOT_DIR / "chroma_db")
)

CHROMA_COLLECTION = os.getenv(
    "CHROMA_COLLECTION",
    "Restaurant_Chez_Ketchup"
)

EMBEDDING_BASE_URL = os.getenv(
    "EMBEDDING_BASE_URL",
    "http://localhost:11434"
).rstrip("/")

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "bge-m3"
)

EMBEDDING_API_KEY = os.getenv("EMBEDDING_API_KEY", "")

EMBEDDING_TIMEOUT = float(
    os.getenv("EMBEDDING_TIMEOUT", "60")
)


# =====================================================
# 2. ENDPOINT EMBEDDINGS
# =====================================================

def embedding_endpoint():
    base = EMBEDDING_BASE_URL

    if not base.endswith("/api"):
        base += "/api"

    return f"{base}/embed"


# =====================================================
# 3. GENERATION DES EMBEDDINGS
# =====================================================

def embed_texts(texts: list[str]) -> list[list[float]]:

    if not texts:
        return []

    headers = {
        "Content-Type": "application/json"
    }

    if EMBEDDING_API_KEY:
        headers["Authorization"] = (
            f"Bearer {EMBEDDING_API_KEY}"
        )

    payload = {
        "model": EMBEDDING_MODEL,
        "input": texts
    }

    try:
        with httpx.Client(
            timeout=EMBEDDING_TIMEOUT
        ) as client:

            response = client.post(
                embedding_endpoint(),
                json=payload,
                headers=headers
            )

            response.raise_for_status()
            data = response.json()

        embeddings = data.get("embeddings")

        if (
            not embeddings
            or len(embeddings) != len(texts)
        ):
            raise ValueError(
                "Réponse embeddings invalide."
            )

        return embeddings

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"Erreur embeddings HTTP "
            f"{exc.response.status_code}: "
            f"{exc.response.text[:500]}"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            f"Connexion embeddings impossible : {exc}"
        ) from exc


# =====================================================
# 4. CONNEXION A LA BASE EXISTANTE
# =====================================================

if not Path(CHROMA_PATH).exists():
    raise FileNotFoundError(
        f"Base ChromaDB introuvable : {CHROMA_PATH}"
    )

client = chromadb.PersistentClient(
    path=CHROMA_PATH
)

# Ne pas créer silencieusement une nouvelle collection.
collection = client.get_collection(
    name=CHROMA_COLLECTION
)


# =====================================================
# 5. RECHERCHE SEMANTIQUE
# =====================================================

def retrieve_documents(
    question: str,
    top_k: int = 4
):

    count = collection.count()

    if count == 0:
        return []

    query_embedding = embed_texts([question])[0]

    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, count),
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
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
        for doc, meta, distance in zip(
            docs, metas, distances
        )
    ]


# =====================================================
# 6. VERIFICATION
# =====================================================

def chroma_status():

    return {
        "path": CHROMA_PATH,
        "collection": collection.name,
        "count": collection.count(),
        "embedding_model": EMBEDDING_MODEL
    }
