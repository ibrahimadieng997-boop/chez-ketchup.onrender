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
Stockage et recherche vectorielle Chez Ketchup avec ChromaDB + Gemini Embeddings.

- Aucun modèle local (PyTorch / sentence-transformers) n'est chargé.
- Les embeddings sont générés par l'API Gemini.
- Le menu SQL reste la source de vérité.
- Les IDs Chroma sont stables.
- Les documents inchangés ne sont pas ré-encodés à chaque redémarrage.
"""

import hashlib
import logging
import os
import time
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
    "Restaurant_Chez_Ketchup_GEMINI_768",
)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_EMBED_MODEL = os.getenv(
    "GEMINI_EMBED_MODEL",
    "gemini-embedding-001",
).strip()

# gemini-embedding-001 accepte une dimension de sortie configurable.
# On utilise 768 pour limiter le stockage tout en gardant une bonne qualité.
EMBEDDING_DIMENSION = int(os.getenv("EMBEDDING_DIMENSION", "768"))
EMBEDDING_BATCH_SIZE = max(1, min(int(os.getenv("EMBEDDING_BATCH_SIZE", "5")), 100))
EMBEDDING_TIMEOUT = float(os.getenv("EMBEDDING_TIMEOUT", "60"))
EMBEDDING_MAX_RETRIES = max(0, int(os.getenv("EMBEDDING_MAX_RETRIES", "2")))

os.makedirs(CHROMA_PATH, exist_ok=True)
client = chromadb.PersistentClient(path=CHROMA_PATH)

collection = client.get_or_create_collection(
    name=CHROMA_COLLECTION,
    metadata={"hnsw:space": "cosine"},
)


# ---------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------

def _chunks(values: list[str], size: int) -> Iterable[list[str]]:
    for start in range(0, len(values), size):
        yield values[start:start + size]


def _normalize_vector(values: list[float]) -> list[float]:
    """Normalisation L2 des vecteurs Gemini de dimension réduite."""
    norm = sum(float(value) ** 2 for value in values) ** 0.5
    if norm == 0:
        raise RuntimeError("Gemini a retourné un vecteur nul.")
    return [float(value) / norm for value in values]


def _document_hash(document: str, metadata: dict[str, Any]) -> str:
    """Empreinte stable du texte et des métadonnées utiles."""
    payload = document + "|" + repr(sorted(metadata.items()))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------
# Gemini Embeddings
# ---------------------------------------------------------------------

def embed_texts(
    texts: list[str],
    task_type: str = "RETRIEVAL_DOCUMENT",
) -> list[list[float]]:
    """
    Génère des embeddings via Gemini batchEmbedContents.
    task_type : RETRIEVAL_DOCUMENT pour indexer, RETRIEVAL_QUERY pour chercher.
    """
    if not texts:
        return []

    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY est absente des variables d'environnement Render."
        )

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_EMBED_MODEL}:batchEmbedContents"
    )
    headers = {"x-goog-api-key": GEMINI_API_KEY}
    all_vectors: list[list[float]] = []

    with httpx.Client(timeout=EMBEDDING_TIMEOUT) as http:
        for batch in _chunks(texts, EMBEDDING_BATCH_SIZE):
            payload = {
                "requests": [
                    {
                        "model": f"models/{GEMINI_EMBED_MODEL}",
                        "content": {"parts": [{"text": text}]},
                        "taskType": task_type,
                        "outputDimensionality": EMBEDDING_DIMENSION,
                    }
                    for text in batch
                ]
            }

            last_error = None
            for attempt in range(EMBEDDING_MAX_RETRIES + 1):
                try:
                    response = http.post(url, json=payload, headers=headers)
                    response.raise_for_status()
                    result = response.json()
                    embeddings = result.get("embeddings") or []

                    if len(embeddings) != len(batch):
                        raise RuntimeError(
                            "Gemini a retourné un nombre d'embeddings différent "
                            "du nombre de textes envoyés."
                        )

                    for item in embeddings:
                        values = item.get("values")
                        if not values:
                            raise RuntimeError(
                                "Gemini a retourné un embedding vide ou invalide."
                            )
                        if len(values) != EMBEDDING_DIMENSION:
                            raise RuntimeError(
                                "Dimension incorrecte : "
                                f"{len(values)} au lieu de {EMBEDDING_DIMENSION}."
                            )
                        all_vectors.append(_normalize_vector(values))
                    last_error = None
                    break

                except httpx.HTTPStatusError as exc:
                    status = exc.response.status_code
                    details = exc.response.text[:1200]
                    last_error = RuntimeError(
                        f"Gemini Embeddings HTTP {status}: {details}"
                    )
                    # Une erreur de quota/journalière ne sera pas corrigée
                    # par une longue boucle de retries.
                    if status == 429:
                        logger.error(
                            "Quota Gemini Embeddings atteint. Vérifie les quotas "
                            "et la facturation du projet Google AI."
                        )
                        raise last_error from exc
                    if status not in (500, 502, 503, 504) or attempt >= EMBEDDING_MAX_RETRIES:
                        raise last_error from exc
                    time.sleep(min(2 ** attempt, 8))

                except httpx.HTTPError as exc:
                    last_error = RuntimeError(
                        f"Erreur réseau Gemini Embeddings : {exc}"
                    )
                    if attempt >= EMBEDDING_MAX_RETRIES:
                        raise last_error from exc
                    time.sleep(min(2 ** attempt, 8))

            if last_error is not None:
                raise last_error

    return all_vectors


# ---------------------------------------------------------------------
# Fonctions génériques utilisées par le RAG
# ---------------------------------------------------------------------

def add_documents(
    ids: list[str],
    documents: list[str],
    metadatas: list[dict[str, Any]],
) -> None:
    """
    Ajoute ou met à jour des documents.
    Les textes identiques avec les mêmes métadonnées ne sont pas ré-encodés.
    """
    if not documents:
        return

    if not (len(ids) == len(documents) == len(metadatas)):
        raise ValueError(
            "ids, documents et metadatas doivent avoir la même longueur."
        )

    existing = collection.get(
        ids=ids,
        include=["documents", "metadatas"],
    )
    existing_map = {}
    for doc_id, old_doc, old_meta in zip(
        existing.get("ids") or [],
        existing.get("documents") or [],
        existing.get("metadatas") or [],
    ):
        existing_map[doc_id] = (old_doc, old_meta or {})

    ids_to_upsert = []
    docs_to_upsert = []
    metas_to_upsert = []

    for doc_id, document, metadata in zip(ids, documents, metadatas):
        metadata = dict(metadata or {})
        digest = _document_hash(document, metadata)
        old = existing_map.get(doc_id)

        if old and old[0] == document:
            old_meta = dict(old[1] or {})
            if old_meta.get("content_hash") == digest:
                continue

        metadata["content_hash"] = digest
        ids_to_upsert.append(doc_id)
        docs_to_upsert.append(document)
        metas_to_upsert.append(metadata)

    if not ids_to_upsert:
        logger.info("ChromaDB : aucun document modifié, embeddings non recalculés.")
        return

    vectors = embed_texts(
        docs_to_upsert,
        task_type="RETRIEVAL_DOCUMENT",
    )

    collection.upsert(
        ids=ids_to_upsert,
        documents=docs_to_upsert,
        metadatas=metas_to_upsert,
        embeddings=vectors,
    )
    logger.info(
        "ChromaDB : %s document(s) ajouté(s)/mis à jour.",
        len(ids_to_upsert),
    )


def retrieve_documents(question: str, top_k: int = 6) -> list[dict[str, Any]]:
    """Recherche les documents les plus proches de la question."""
    if not question or not question.strip():
        return []

    total = collection.count()
    if total == 0:
        return []

    vector = embed_texts(
        [question.strip()],
        task_type="RETRIEVAL_QUERY",
    )[0]

    result = collection.query(
        query_embeddings=[vector],
        n_results=min(max(1, top_k), total),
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
    if value is None:
        return ""
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _product_to_document(product: Product) -> tuple[str, dict[str, Any]]:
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
    Synchronise le menu SQL vers ChromaDB sans ré-encoder les produits inchangés.
    Les documents d'information du restaurant sont conservés.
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
                "Produit SQL ignoré : nom vide (id=%s).",
                getattr(product, "id", "inconnu"),
            )
            continue

        document, metadata = _product_to_document(product)
        expected_ids.append(f"menu_product_{product.id}")
        documents.append(document)
        metadatas.append(metadata)

    # Ne pas supprimer l'ancien menu si la requête SQL retourne zéro produit :
    # cela protège contre une base SQL momentanément vide/non initialisée.
    if not expected_ids:
        logger.warning(
            "Aucun produit actif trouvé en SQL : aucune suppression Chroma effectuée."
        )
        return {"indexed": 0, "deleted": 0}

    add_documents(
        ids=expected_ids,
        documents=documents,
        metadatas=metadatas,
    )

    old_menu = collection.get(
        where={"document_type": "menu_item"},
        include=["metadatas"],
    )
    expected_set = set(expected_ids)
    stale_ids = [
        old_id
        for old_id in (old_menu.get("ids") or [])
        if old_id not in expected_set
    ]

    if stale_ids:
        collection.delete(ids=stale_ids)

    logger.info(
        "Menu ChromaDB synchronisé : %s produit(s) actif(s), "
        "%s ancienne(s) entrée(s) supprimée(s).",
        len(expected_ids),
        len(stale_ids),
    )
    return {"indexed": len(expected_ids), "deleted": len(stale_ids)}


def get_chroma_status() -> dict[str, Any]:
    """Informations utiles pour les diagnostics."""
    return {
        "path": CHROMA_PATH,
        "collection": collection.name,
        "count": collection.count(),
        "embedding_model": GEMINI_EMBED_MODEL,
        "embedding_dimension": EMBEDDING_DIMENSION,
    }

