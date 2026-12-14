# app/chroma_store.py
import os
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_db")
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "chez_ketchup_menu")
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

embedding_function = SentenceTransformerEmbeddingFunction(
    model_name=EMBEDDING_MODEL
)

client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_or_create_collection(
    name=CHROMA_COLLECTION,
    embedding_function=embedding_function,
    metadata={"hnsw:space": "cosine"}
)


def retrieve_documents(question: str, top_k: int = 5):
    """Recherche sémantique dans la collection avec le même embedding que l'indexation."""
    if collection.count() == 0:
        return []

    result = collection.query(
        query_texts=[question],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"]
    )

    docs = result.get("documents", [[]])[0]
    metas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]

    return [
        {"document": doc, "metadata": meta or {}, "distance": float(distance)}
        for doc, meta, distance in zip(docs, metas, distances)
    ]


def menu_items():
    """Retourne les entrées de menu, utiles pour une question exhaustive sur la carte."""
    result = collection.get(
        where={"document_type": "menu_item"},
        include=["documents", "metadatas"]
    )
    return [
        {"document": doc, "metadata": meta or {}}
        for doc, meta in zip(result.get("documents") or [], result.get("metadatas") or [])
    ]
