import os
from pathlib import Path

import chromadb
import httpx

# Chemin racine du projet
ROOT_DIR = Path(__file__).resolve().parent.parent

# Base ChromaDB intégrée au projet
CHROMA_PATH = Path(
    os.getenv("CHROMA_PATH", str(ROOT_DIR / "chroma_db"))
).resolve()

CHROMA_COLLECTION = os.getenv(
    "CHROMA_COLLECTION",
    "Restaurant_Chez_Ketchup"
)

# Vérification de la base
if not CHROMA_PATH.exists():
    raise FileNotFoundError(
        f"Base ChromaDB introuvable : {CHROMA_PATH}"
    )

if not (CHROMA_PATH / "chroma.sqlite3").exists():
    raise FileNotFoundError(
        f"Fichier chroma.sqlite3 introuvable dans : {CHROMA_PATH}"
    )

# Connexion à la base existante
client = chromadb.PersistentClient(
    path=str(CHROMA_PATH)
)

# Charger la collection existante sans en créer une nouvelle
collection = client.get_collection(
    name=CHROMA_COLLECTION
)

print("✅ ChromaDB connectée")
print("📁 Chemin :", CHROMA_PATH)
print("📚 Collection :", CHROMA_COLLECTION)
print("📊 Nombre de documents :", collection.count())
