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

"""
Stockage et recherche vectorielle du menu Chez Ketchup avec ChromaDB.

Le menu officiel est synchronisé depuis la base SQLAlchemy :
- les produits disponibles sont indexés ;
- les produits désactivés/supprimés sont retirés de l'index ;
- les identifiants Chroma sont stables (menu_product_<id>) ;
- les embeddings sont générés avec l'API Gemini.

Ce module conserve les fonctions collection, embed_texts, add_documents
et retrieve_documents utilisées par rag_service.py.
"""

import logging
import os
from typing import Any, Iterable

import chromadb
import httpx
from sqlalchemy.orm import Session

from .models import Product

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------

CHROMA_PATH = os.getenv("CHROMA_PATH", "/tmp/chroma_db")
CHROMA_COLLECTION = os.getenv(
    "CHROMA_COLLECTION",
    "Restaurant_Chez_Ketchup",
)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_EMBED_MODEL = os.getenv(
    "GEMINI_EMBED_MODEL",
    "gemini-embedding-001",
).strip()

EMBEDDING_DIMENSION = int(os.getenv("EMBEDDING_DIMENSION", "768"))
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "80"))
EMBEDDING_TIMEOUT = float(os.getenv("EMBEDDING_TIMEOUT", "120"))

# Le chemin doit pointer vers un disque persistant si l'application
# est hébergée sur Render et doit conserver Chroma après redémarrage.
os.makedirs(CHROMA_PATH, exist_ok=True)

client = chromadb.PersistentClient(path=CHROMA_PATH)

collection = client.get_or_create_collection(
    name=CHROMA_COLLECTION,
    configuration={"hnsw": {"space": "cosine"}},
)


# ---------------------------------------------------------------------
# Embeddings Gemini
# ---------------------------------------------------------------------

def _chunks(values: list[str], size: int) -> Iterable[list[str]]:
    """Découpe une liste en lots de taille maximale size."""
    for start in range(0, len(values), size):
        yield values[start:start + size]


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Génère les embeddings Gemini pour une liste de textes.

    Retourne une liste de vecteurs dans le même ordre que les textes.
    """
    if not texts:
        return []

    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY est absente. Configure cette variable "
            "dans les variables d'environnement du serveur."
        )

    all_embeddings: list[list[float]] = []
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_EMBED_MODEL}:batchEmbedContents"
    )

    for batch in _chunks(texts, max(1, EMBEDDING_BATCH_SIZE)):
        payload = {
            "requests": [
                {
                    "model": f"models/{GEMINI_EMBED_MODEL}",
                    "content": {"parts": [{"text": text}]},
                    "outputDimensionality": EMBEDDING_DIMENSION,
                }
                for text in batch
            ]
        }

        try:
            response = httpx.post(
                url,
                json=payload,
                headers={"x-goog-api-key": GEMINI_API_KEY},
                timeout=EMBEDDING_TIMEOUT,
            )
            response.raise_for_status()
            result = response.json()
        except httpx.HTTPStatusError as exc:
            details = exc.response.text[:1500]
            logger.error(
                "Erreur API Gemini Embeddings (%s) : %s",
                exc.response.status_code,
                details,
            )
            raise RuntimeError(
                f"Gemini Embeddings a répondu HTTP "
                f"{exc.response.status_code}: {details}"
            ) from exc
        except httpx.HTTPError as exc:
            logger.exception("Impossible de contacter Gemini Embeddings.")
            raise RuntimeError(
                f"Erreur réseau Gemini Embeddings : {exc}"
            ) from exc

        embeddings = result.get("embeddings", [])
        if len(embeddings) != len(batch):
            raise RuntimeError(
                "Gemini a retourné un nombre d'embeddings différent "
                "du nombre de textes envoyés."
            )

        for item in embeddings:
            vector = item.get("values")
            if not vector:
                raise RuntimeError(
                    "Gemini a retourné un embedding vide ou invalide."
                )
            all_embeddings.append(vector)

    return all_embeddings


# ---------------------------------------------------------------------
# Fonctions génériques utilisées par le RAG
# ---------------------------------------------------------------------

def add_documents(
    ids: list[str],
    documents: list[str],
    metadatas: list[dict[str, Any]],
) -> None:
    """Ajoute ou met à jour des documents dans ChromaDB."""
    if not documents:
        return

    if not (len(ids) == len(documents) == len(metadatas)):
        raise ValueError(
            "ids, documents et metadatas doivent avoir la même longueur."
        )

    vectors = embed_texts(documents)

    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=vectors,
    )


def retrieve_documents(question: str, top_k: int = 6) -> list[dict[str, Any]]:
    """Recherche les documents les plus proches de la question."""
    if not question or not question.strip():
        return []

    if collection.count() == 0:
        return []

    vector = embed_texts([question])[0]
    result = collection.query(
        query_embeddings=[vector],
        n_results=min(max(1, top_k), collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    documents = result.get("documents") or [[]]
    metadatas = result.get("metadatas") or [[]]
    distances = result.get("distances") or [[]]

    if not documents or not documents[0]:
        return []

    return [
        {
            "document": document,
            "metadata": metadata or {},
            "distance": distance,
        }
        for document, metadata, distance in zip(
            documents[0],
            metadatas[0],
            distances[0],
        )
    ]


# ---------------------------------------------------------------------
# Synchronisation officielle SQL -> ChromaDB
# ---------------------------------------------------------------------

def _safe_metadata_value(value: Any) -> str | int | float | bool:
    """Convertit une valeur SQL en type accepté par les métadonnées Chroma."""
    if value is None:
        return ""
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _product_to_document(product: Product) -> tuple[str, dict[str, Any]]:
    """Construit le texte RAG et les métadonnées d'un produit SQL."""
    name = str(getattr(product, "name", "") or "").strip()
    description = str(getattr(product, "description", "") or "").strip()
    category = str(getattr(product, "category", "") or "Autres").strip()

    price = getattr(product, "price", None)
    price_text = (
        f"{price} FCFA"
        if price is not None and str(price).strip()
        else "Prix non renseigné"
    )

    document = (
        f"Produit : {name}\n"
        f"Catégorie : {category}\n"
        f"Description : {description or 'Aucune description renseignée.'}\n"
        f"Prix : {price_text}\n"
        "Disponibilité : disponible à la commande."
    )

    # Si le modèle Product possède un champ price_status, on le respecte.
    # Sinon, les prix du menu de démonstration restent explicitement signalés.
    price_status = getattr(
        product,
        "price_status",
        "demo_non_valide",
    ) or "demo_non_valide"

    metadata = {
        "document_type": "menu_item",
        "source": "menu_sql",
        "product_id": _safe_metadata_value(product.id),
        "name": name,
        "category": category,
        "price": _safe_metadata_value(price),
        "price_status": str(price_status),
        "available": True,
    }

    return document, metadata


def sync_menu_from_db(db: Session) -> dict[str, int]:
    """
    Synchronise le menu SQLAlchemy vers ChromaDB.

    La table Product est la source de vérité :
    - seuls les produits avec available=True sont indexés ;
    - chaque produit possède un ID Chroma stable ;
    - les anciennes entrées de menu absentes du menu SQL actif sont supprimées ;
    - les autres documents RAG (FAQ, informations restaurant, etc.)
      ne sont pas supprimés.

    Cette fonction doit être appelée après le seed SQL et après chaque
    création, modification ou désactivation d'un produit.
    """
    products = (
        db.query(Product)
        .filter(Product.available.is_(True))
        .order_by(Product.id.asc())
        .all()
    )

    expected_ids: list[str] = []
    documents: list[str] = []
    metadatas: list[dict[str, Any]] = []

    for product in products:
        if not getattr(product, "name", None):
            logger.warning(
                "Produit SQL ignoré car son nom est vide (id=%s).",
                getattr(product, "id", "inconnu"),
            )
            continue

        document, metadata = _product_to_document(product)
        expected_ids.append(f"menu_product_{product.id}")
        documents.append(document)
        metadatas.append(metadata)

    # Indexer/mettre à jour les produits actifs.
    if expected_ids:
        add_documents(
            ids=expected_ids,
            documents=documents,
            metadatas=metadatas,
        )

    # Retirer les anciens documents de menu, y compris ceux provenant
    # de l'ancien script d'ingestion, afin d'éviter les plats obsolètes.
    old_menu = collection.get(
        where={"document_type": "menu_item"},
        include=["metadatas"],
    )

    old_ids = old_menu.get("ids", [])
    stale_ids = [
        old_id
        for old_id in old_ids
        if old_id not in set(expected_ids)
    ]

    if stale_ids:
        collection.delete(ids=stale_ids)

    logger.info(
        "Menu ChromaDB synchronisé : %s produit(s) actif(s), "
        "%s ancienne(s) entrée(s) supprimée(s).",
        len(expected_ids),
        len(stale_ids),
    )

    return {
        "indexed": len(expected_ids),
        "deleted": len(stale_ids),
    }

