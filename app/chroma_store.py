import os
import chromadb
import httpx

CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "Restaurant_Chez_Ketchup")

client = chromadb.CloudClient(
    api_key=os.environ["CHROMA_API_KEY"],
    tenant=os.environ["CHROMA_TENANT"],
    database=os.environ["CHROMA_DATABASE"],
)

# Crée la collection si elle n'existe pas, sinon la réutilise
collection = client.get_or_create_collection(
    name=CHROMA_COLLECTION,
    configuration={"hnsw": {"space": "cosine"}},
)

EMBEDDING_BASE_URL = os.getenv(
    "EMBEDDING_BASE_URL",
    os.getenv("OLLAMA_BASE_URL", "https://ollama.com/api"),
).rstrip("/")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "bge-m3")
EMBEDDING_API_KEY = os.getenv("EMBEDDING_API_KEY", os.getenv("OLLAMA_API_KEY", ""))


def embed_texts(texts: list[str]) -> list[list[float]]:
    headers = {"Content-Type": "application/json"}
    if EMBEDDING_API_KEY:
        headers["Authorization"] = f"Bearer {EMBEDDING_API_KEY}"

    r = httpx.post(
        f"{EMBEDDING_BASE_URL}/embed",
        json={"model": EMBEDDING_MODEL, "input": texts},
        headers=headers,
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["embeddings"]


def add_documents(ids, documents, metadatas):
    embeddings = embed_texts(documents)
    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings,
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
