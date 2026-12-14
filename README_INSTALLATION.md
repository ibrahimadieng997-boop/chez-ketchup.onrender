# Chef Ketchup AI — RAG avec FastAPI + ChromaDB + Ollama

## Architecture
Question client -> embeddings multilingues -> recherche ChromaDB -> contexte documentaire
-> Ollama `/api/chat` -> réponse fondée sur le contexte.

## 1. Installer les dépendances
Ajouter à `requirements.txt` :
```
chromadb==1.0.15
sentence-transformers==4.1.0
httpx==0.28.1
```
Puis `pip install -r requirements.txt`.

## 2. Ajouter les fichiers
- Copier `app/chroma_store.py` dans `app/`
- Remplacer `app/chatbot_routes.py` par celui fourni
- Copier `app/rag_service.py` dans `app/`
- Copier `scripts/` à la racine du dépôt

Dans `app/main.py`, vérifier que le routeur est enregistré une seule fois :
```
from .chatbot_routes import router as chatbot_router
app.include_router(chatbot_router)
```
Ne pas enregistrer l'ancien routeur en plus.

## 3. Indexer le catalogue PDF dans ChromaDB
À la racine du projet :
```
python -m scripts.ingest_menu_chroma
```
Le script importe 43 entrées du PDF. Les prix sont explicitement marqués comme prix de démonstration.

## 4. Configurer Ollama
Sur une machine ou un serveur qui exécute Ollama :
```
ollama pull llama3.2:3b
ollama serve
```
Pour un test local, définir :
```
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:3b
```
Important : sur Render, `localhost` désigne le conteneur Render, pas ton ordinateur.
Il faut donc une instance Ollama distante, joignable depuis Render, avec URL HTTPS
et accès réseau protégé. Ne publie pas le port Ollama directement sur Internet sans
authentification. Si ton fournisseur Ollama fournit une URL compatible API et une clé,
renseigne aussi `OLLAMA_API_KEY`.

## 5. Variables d'environnement
```
CHROMA_PATH=/var/data/chroma_db
CHROMA_COLLECTION=chez_ketchup_menu
OLLAMA_BASE_URL=https://ADRESSE-DE-TON-SERVEUR-OLLAMA
OLLAMA_MODEL=llama3.2:3b
OLLAMA_API_KEY=
RAG_TOP_K=6
RAG_MAX_DISTANCE=0.75
OLLAMA_TIMEOUT=90
```
`OLLAMA_BASE_URL` doit être la racine de l'API, sans `/api/chat` à la fin.

## 6. Render
- Ajouter un disque persistant au service si ChromaDB est stocké localement.
- Point de montage conseillé : `/var/data`
- `CHROMA_PATH=/var/data/chroma_db`
- Les fichiers du disque seulement sont conservés après redéploiement. Les disques Render sont disponibles sur les services payants et imposent certaines limites de mise à l'échelle.
- Déployer l'API FastAPI et vérifier que la commande de démarrage écoute sur `0.0.0.0` et le port `PORT`.
- Importer les documents dans l'environnement de production. Le disque persistant Render n'est pas accessible depuis les commandes de build; exécuter l'import au runtime via une commande administrative temporaire ou un endpoint d'administration protégé, puis le désactiver.

## 7. Tests
Santé :
```
GET /api/chatbot/health
```
Question :
```
POST /api/chatbot
Content-Type: application/json

{
  "message": "Combien coûte le Thiébou Dieune ?",
  "language": "fr"
}
```
Autres tests :
- "Quels plats proposez-vous ?"
- "Quels sont vos desserts ?"
- "Comment payer avec Wave ?"
- "Quels sont vos horaires ?"

## 8. Limites / sécurité
- Le LLM ne doit répondre qu'avec le contexte ChromaDB.
- Si aucun passage pertinent n'est retrouvé, une réponse d'absence d'information est renvoyée sans appeler le LLM.
- Le seuil de distance `RAG_MAX_DISTANCE` est un réglage à tester sur les questions réelles.
- Les prix du PDF sont fictifs/démonstration et doivent être validés avant production.
- Les horaires et le numéro Orange Money ne sont pas présents dans le PDF : le chatbot doit le dire.
- Ne jamais demander au client PIN, OTP ou mot de passe.
