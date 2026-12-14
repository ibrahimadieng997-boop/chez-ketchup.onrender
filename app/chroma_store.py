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
Stockage et recherche vectorielle de Chez Ketchup avec ChromaDB + BGE-M3 local.

Dépendances :
    pip install chromadb sentence-transformers torch sqlalchemy

Variables d'environnement recommandées sur Render :
    CHROMA_PATH=/var/data/chroma_db
    CHROMA_COLLECTION=Restaurant_Chez_Ketchup_BGE_M3
    EMBEDDING_MODEL=BAAI/bge-m3
    EMBEDDING_DEVICE=cpu
    EMBEDDING_BATCH_SIZE=8
    EMBEDDING_CACHE=/var/data/huggingface

IMPORTANT :
- Ce module n'appelle plus l'API Gemini pour les embeddings.
- BGE-M3 produit des vecteurs de dimension 1024.
- Une nouvelle collection est utilisée par défaut pour éviter de mélanger
  les anciens vecteurs Gemini (768 dimensions) avec les vecteurs BGE-M3.
- Le modèle est téléchargé depuis Hugging Face au premier encodage.
- Les coordonnées du restaurant peuvent être stockées avec add_documents()
  sans être supprimées par sync_menu_from_db().
"""

from __future__ import annotations

import logging
import os
from typing import Any, Iterable

import chromadb
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session

from .models import Product

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------

CHROMA_PATH = os.getenv("CHROMA_PATH", "/tmp/chroma_db")
CHROMA_COLLECTION = os.getenv(
    "CHROMA_COLLECTION",
    "Restaurant_Chez_Ketchup_BGE_M3",
)

EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3")
EMBEDDING_DEVICE = os.getenv("EMBEDDING_DEVICE", "cpu")
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "8"))
EMBEDDING_MAX_SEQ_LENGTH = int(os.getenv("EMBEDDING_MAX_SEQ_LENGTH", "512"))
EMBEDDING_CACHE = os.getenv("EMBEDDING_CACHE", "").strip()

os.makedirs(CHROMA_PATH, exist_ok=True)

if EMBEDDING_CACHE:
    os.makedirs(EMBEDDING_CACHE, exist_ok=True)
    os.environ.setdefault("HF_HOME", EMBEDDING_CACHE)
    os.environ.setdefault("HUGGINGFACE_HUB_CACHE", EMBEDDING_CACHE)

client = chromadb.PersistentClient(path=CHROMA_PATH)

collection = client.get_or_create_collection(
    name=CHROMA_COLLECTION,
    metadata={"hnsw:space": "cosine"},
)

_embedding_model: SentenceTransformer | None = None


# ---------------------------------------------------------------------
# Chargement paresseux du modèle BGE-M3
# ---------------------------------------------------------------------

def _get_embedding_model() -> SentenceTransformer:
    """Charge BGE-M3 une seule fois, au premier besoin d'embedding."""
    global _embedding_model

    if _embedding_model is None:
        logger.info(
            "Chargement du modèle d'embeddings %s sur %s...",
            EMBEDDING_MODEL_NAME,
            EMBEDDING_DEVICE,
        )
        try:
            _embedding_model = SentenceTransformer(
                EMBEDDING_MODEL_NAME,
                device=EMBEDDING_DEVICE,
                trust_remote_code=True,
                cache_folder=EMBEDDING_CACHE or None,
            )
            _embedding_model.max_seq_length = EMBEDDING_MAX_SEQ_LENGTH
        except Exception as exc:
            logger.exception("Échec du chargement de BGE-M3.")
            raise RuntimeError(
                "Impossible de charger BGE-M3. Vérifie la mémoire disponible "
                "sur Render, la connexion à Hugging Face et les dépendances "
                "sentence-transformers/torch."
            ) from exc

        logger.info("Modèle BGE-M3 chargé.")

    return _embedding_model


# ---------------------------------------------------------------------
# Embeddings locaux
# ---------------------------------------------------------------------

def _chunks(values: list[str], size: int) -> Iterable[list[str]]:
    """Découpe une liste en lots de taille maximale size."""
    for start in range(0, len(values), size):
        yield values[start:start + size]


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Génère les embeddings BGE-M3 localement.

    Retourne les vecteurs dans le même ordre que les textes.
    BGE-M3 produit des vecteurs denses de dimension 1024.
    """
    if not texts:
        return []

    cleaned_texts = [
        str(text).strip() if text is not None else ""
        for text in texts
    ]

    if any(not text for text in cleaned_texts):
        raise ValueError("La liste contient un texte vide : embedding impossible.")

    model = _get_embedding_model()
    vectors: list[list[float]] = []

    try:
        for batch in _chunks(cleaned_texts, max(1, EMBEDDING_BATCH_SIZE)):
            encoded = model.encode(
                batch,
                batch_size=max(1, EMBEDDING_BATCH_SIZE),
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
            vectors.extend(vector.tolist() for vector in encoded)
    except Exception as exc:
        logger.exception("Erreur pendant la génération des embeddings BGE-M3.")
        raise RuntimeError(f"Échec de génération des embeddings BGE-M3 : {exc}") from exc

    if len(vectors) != len(cleaned_texts):
        raise RuntimeError(
            "BGE-M3 a retourné un nombre de vecteurs différent "
            "du nombre de textes envoyés."
        )

    if vectors and len(vectors[0]) != 1024:
        raise RuntimeError(
            f"Dimension inattendue pour BGE-M3 : {len(vectors[0])} "
            "(1024 attendue)."
        )

    return vectors


# ---------------------------------------------------------------------
# Fonctions génériques utilisées par le RAG et l'ingestion
# ---------------------------------------------------------------------

def add_documents(
    ids: list[str],
    documents: list[str],
    metadatas: list[dict[str, Any]],
) -> None:
    """Ajoute ou met à jour des documents avec des IDs stables."""
    if not documents:
        return

    if not (len(ids) == len(documents) == len(metadatas)):
        raise ValueError(
            "ids, documents et metadatas doivent avoir la même longueur."
        )

    if len(set(ids)) != len(ids):
        raise ValueError("Les IDs fournis contiennent des doublons.")

    vectors = embed_texts(documents)

    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=vectors,
    )

    logger.info("%s document(s) ajouté(s)/mis à jour dans ChromaDB.", len(ids))


def retrieve_documents(question: str, top_k: int = 6) -> list[dict[str, Any]]:
    """Recherche les documents les plus proches de la question."""
    if not question or not question.strip():
        return []

    total = collection.count()
    if total == 0:
        return []

    vector = embed_texts([question.strip()])[0]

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
    """Convertit une valeur SQL en type accepté par Chroma."""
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

    La table Product est la source de vérité pour les plats :
    - seuls les produits available=True sont indexés ;
    - les IDs Chroma sont stables ;
    - les anciennes entrées de menu sont supprimées ;
    - les documents restaurant_info (adresse, téléphones, liens) sont conservés.

    Si aucun produit actif n'existe, aucune suppression massive n'est effectuée.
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

    # Si le menu SQL est vide, ne pas effacer accidentellement tout l'index.
    if not expected_ids:
        logger.warning(
            "Aucun produit actif trouvé en SQL : synchronisation Chroma ignorée "
            "pour éviter une suppression accidentelle du menu."
        )
        return {"indexed": 0, "deleted": 0}

    # Upsert des produits actifs. Les embeddings ne sont calculés que pour
    # ces documents, et non à chaque simple lecture du chatbot.
    add_documents(
        ids=expected_ids,
        documents=documents,
        metadatas=metadatas,
    )

    old_menu = collection.get(
        where={"document_type": "menu_item"},
        include=["metadatas"],
    )

    old_ids = old_menu.get("ids", [])
    expected_id_set = set(expected_ids)
    stale_ids = [old_id for old_id in old_ids if old_id not in expected_id_set]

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


# ---------------------------------------------------------------------
# Diagnostic simple
# ---------------------------------------------------------------------

def get_chroma_status() -> dict[str, Any]:
    """Retourne la configuration et le nombre de documents indexés."""
    return {
        "collection": collection.name,
        "count": collection.count(),
        "chroma_path": CHROMA_PATH,
        "embedding_model": EMBEDDING_MODEL_NAME,
        "embedding_device": EMBEDDING_DEVICE,
        "embedding_dimension": 1024,
    }
