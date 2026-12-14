import os
import logging
import chromadb
import httpx

logger = logging.getLogger(__name__)

CHROMA_PATH = os.getenv("CHROMA_PATH", "/tmp/chroma_db")
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "Restaurant_Chez_Ketchup")

client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_or_create_collection(
    name=CHROMA_COLLECTION,
    configuration={"hnsw": {"space": "cosine"}},
)

EMBEDDING_BASE_URL = os.getenv(
    "EMBEDDING_BASE_URL",
    os.getenv("OLLAMA_BASE_URL", "https://ollama.com/api"),
).rstrip("/")

if not EMBEDDING_BASE_URL.endswith("/api"):
    EMBEDDING_BASE_URL += "/api"

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "bge-m3")
EMBEDDING_API_KEY = os.getenv("EMBEDDING_API_KEY", os.getenv("OLLAMA_API_KEY", ""))


GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")


def embed_texts(texts: list[str]) -> list[list[float]]:
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:batchEmbedContents"
    )
    payload = {
        "requests": [
            {
                "model": f"models/{GEMINI_MODEL}",
                "content": {"parts": [{"text": t}]},
                "outputDimensionality": 768,
            }
            for t in texts
        ]
    }
    r = httpx.post(
        url,
        json=payload,
        headers={"x-goog-api-key": GEMINI_API_KEY},
        timeout=120,
    )
    r.raise_for_status()
    return [e["values"] for e in r.json()["embeddings"]]

def add_documents(ids, documents, metadatas):
    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embed_texts(documents),
    )


def retrieve_documents(question: str, top_k: int = 6):
    vector = embed_texts([question])[0]
    res = collection.query(
        query_embeddings=[vector],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )
    return [
        {"document": doc, "metadata": meta or {}, "distance": dist}
        for doc, meta, dist in zip(
            res["documents"][0], res["metadatas"][0], res["distances"][0]
        )
    ]


def ensure_indexed():
    """Remplit la base avec le menu si elle est vide."""
    if collection.count() > 0:
        return
    logger.info("Base vide : indexation du menu...")
    from scripts.ingest_menu_chroma import main
    main()


try:
    ensure_indexed()
except Exception:
    logger.exception("Indexation automatique impossible")
