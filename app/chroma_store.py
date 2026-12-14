# import os
# import logging
# import chromadb
# import httpx

# logger = logging.getLogger(__name__)

# CHROMA_PATH = os.getenv("CHROMA_PATH", "/tmp/chroma_db")
# CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "Restaurant_Chez_Ketchup")

# client = chromadb.PersistentClient(path=CHROMA_PATH)
# collection = client.get_or_create_collection(
#     name=CHROMA_COLLECTION,
#     configuration={"hnsw": {"space": "cosine"}},
# )

# EMBEDDING_BASE_URL = os.getenv(
#     "EMBEDDING_BASE_URL",
#     os.getenv("OLLAMA_BASE_URL", "https://ollama.com/api"),
# ).rstrip("/")

# if not EMBEDDING_BASE_URL.endswith("/api"):
#     EMBEDDING_BASE_URL += "/api"

# EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "bge-m3")
# EMBEDDING_API_KEY = os.getenv("EMBEDDING_API_KEY", os.getenv("OLLAMA_API_KEY", ""))


# GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
# GEMINI_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")


# def embed_texts(texts: list[str]) -> list[list[float]]:
#     url = (
#         "https://generativelanguage.googleapis.com/v1beta/models/"
#         f"{GEMINI_MODEL}:batchEmbedContents"
#     )
#     payload = {
#         "requests": [
#             {
#                 "model": f"models/{GEMINI_MODEL}",
#                 "content": {"parts": [{"text": t}]},
#                 "outputDimensionality": 768,
#             }
#             for t in texts
#         ]
#     }
#     r = httpx.post(
#         url,
#         json=payload,
#         headers={"x-goog-api-key": GEMINI_API_KEY},
#         timeout=120,
#     )
#     r.raise_for_status()
#     return [e["values"] for e in r.json()["embeddings"]]

# def add_documents(ids, documents, metadatas):
#     collection.upsert(
#         ids=ids,
#         documents=documents,
#         metadatas=metadatas,
#         embeddings=embed_texts(documents),
#     )


# def retrieve_documents(question: str, top_k: int = 6):
#     vector = embed_texts([question])[0]
#     res = collection.query(
#         query_embeddings=[vector],
#         n_results=top_k,
#         include=["documents", "metadatas", "distances"],
#     )
#     return [
#         {"document": doc, "metadata": meta or {}, "distance": dist}
#         for doc, meta, dist in zip(
#             res["documents"][0], res["metadatas"][0], res["distances"][0]
#         )
#     ]


# def ensure_indexed():
#     """Remplit la base avec le menu si elle est vide."""
#     if collection.count() > 0:
#         return
#     logger.info("Base vide : indexation du menu...")
#     from scripts.ingest_menu_chroma import main
#     main()

import os
import logging
import httpx
import chromadb

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Product

logger = logging.getLogger(__name__)

# ============================================================
# CONFIGURATION CHROMADB
# ============================================================

CHROMA_PATH = os.getenv("CHROMA_PATH", "/tmp/chroma_db")

CHROMA_COLLECTION = os.getenv(
    "CHROMA_COLLECTION",
    "Restaurant_Chez_Ketchup"
)

client = chromadb.PersistentClient(path=CHROMA_PATH)

collection = client.get_or_create_collection(
    name=CHROMA_COLLECTION,
    configuration={"hnsw": {"space": "cosine"}},
)

# ============================================================
# CONFIGURATION GEMINI EMBEDDINGS
# ============================================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

GEMINI_MODEL = os.getenv(
    "GEMINI_EMBED_MODEL",
    "gemini-embedding-001"
)

EMBEDDING_DIMENSION = 768
BATCH_SIZE = 50


# ============================================================
# GENERATION DES EMBEDDINGS
# ============================================================

def embed_texts(texts: list[str]) -> list[list[float]]:

    if not texts:
        return []

    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY manquante.")

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:batchEmbedContents"
    )

    embeddings = []

    with httpx.Client(timeout=120) as http:

        for start in range(0, len(texts), BATCH_SIZE):

            batch = texts[start:start + BATCH_SIZE]

            payload = {
                "requests": [
                    {
                        "model": f"models/{GEMINI_MODEL}",
                        "content": {
                            "parts": [{"text": text}]
                        },
                        "outputDimensionality": EMBEDDING_DIMENSION
                    }
                    for text in batch
                ]
            }

            response = http.post(
                url,
                json=payload,
                headers={
                    "x-goog-api-key": GEMINI_API_KEY
                }
            )

            response.raise_for_status()

            data = response.json()

            embeddings.extend(
                item["values"]
                for item in data["embeddings"]
            )

    if len(embeddings) != len(texts):
        raise RuntimeError(
            "Le nombre d'embeddings générés est incorrect."
        )

    return embeddings


# ============================================================
# AJOUT OU MISE A JOUR DES DOCUMENTS
# ============================================================

def add_documents(ids, documents, metadatas):

    if not documents:
        return

    embeddings = embed_texts(documents)

    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings
    )


# ============================================================
# SYNCHRONISATION DU MENU SQL VERS CHROMADB
# ============================================================

def sync_menu_from_db(db: Session):

    logger.info("Début synchronisation SQL -> ChromaDB")

    # Récupérer uniquement les produits disponibles.
    products = db.scalars(
        select(Product).where(
            Product.available.is_(True)
        )
    ).all()

    ids = []
    documents = []
    metadatas = []

    for product in products:

        product_id = f"menu_product_{product.id}"

        document = f"""
        RESTAURANT : Chez Ketchup
        TYPE : Produit du menu

        NOM : {product.name}

        CATEGORIE : {product.category}

        DESCRIPTION : {product.description or 'Non renseignée'}

        PRIX : {product.price} FCFA

        DISPONIBILITE : Disponible
        """

        metadata = {
            "document_type": "menu_item",
            "source": "menu_sql",
            "product_id": product.id,
            "name": product.name,
            "category": product.category or "Autres",
            "price": float(product.price),
            "price_status": "demo_non_valide",
            "available": True
        }

        ids.append(product_id)
        documents.append(document.strip())
        metadatas.append(metadata)

    # Calculer les embeddings avant de modifier l'index.
    embeddings = embed_texts(documents) if documents else []

    # Identifier les anciens documents du menu.
    existing = collection.get(
        where={"document_type": "menu_item"},
        include=["metadatas"]
    )

    new_ids = set(ids)

    stale_ids = [
        old_id
        for old_id in existing["ids"]
        if old_id not in new_ids
    ]

    # Supprimer uniquement les anciens produits
    # qui n'existent plus ou ne sont plus disponibles.
    if stale_ids:
        collection.delete(ids=stale_ids)

    # Insérer ou actualiser les produits.
    if ids:
        collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=embeddings
        )

    logger.info(
        "Synchronisation terminée : %s produits indexés, "
        "%s anciens documents supprimés.",
        len(ids),
        len(stale_ids)
    )

    return {
        "indexed": len(ids),
        "deleted": len(stale_ids),
        "collection": CHROMA_COLLECTION
    }


# ============================================================
# RECHERCHE SEMANTIQUE
# ============================================================

def retrieve_documents(question: str, top_k: int = 6):

    if not question or not question.strip():
        return []

    vector = embed_texts([question])[0]

    result = collection.query(
        query_embeddings=[vector],
        n_results=min(top_k, max(collection.count(), 1)),
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    if not result["documents"] or not result["documents"][0]:
        return []

    return [
        {
            "document": doc,
            "metadata": meta or {},
            "distance": distance
        }
        for doc, meta, distance in zip(
            result["documents"][0],
            result["metadatas"][0],
            result["distances"][0]
        )
    ]


# try:
#     ensure_indexed()
# except Exception:
#     logger.exception("Indexation automatique impossible")
