# Intégration Chef Ketchup AI

## Fichiers
- `app/chef_ketchup_ai.py` : RAG LangChain + ChromaDB + BGE-M3 + Gemma + NLLB.
- `app/chatbot_routes.py` : endpoint FastAPI `POST /api/chatbot`.
- `static/chef-ketchup-chatbot.css` : panneau, couleurs et animation de clignement.
- `static/chef-ketchup-chatbot.js` : ouverture, fermeture, raccourcis et échanges API.
- `static/assets/chef-ketchup-robot.webp` : mascotte fournie.

## 1. Dépendances
Ajouter à `requirements.txt` :
```
langchain-core
langchain-ollama
langchain-chroma
chromadb
transformers
sentencepiece
accelerate
torch
```
Ne pas remplacer les dépendances existantes de l'application.

## 2. Variables d'environnement
Configurer dans l'environnement du serveur :
```
OLLAMA_BASE_URL=https://ADRESSE-DE-VOTRE-SERVEUR-OLLAMA
OLLAMA_CHAT_MODEL=gemma4:e4b
OLLAMA_EMBED_MODEL=bge-m3
CHROMA_PATH=/chemin/vers/chroma_db
CHROMA_COLLECTION=Restaurant_Chez_Ketchup
NLLB_MODEL=facebook/nllb-200-distilled-600M
```
La valeur `OLLAMA_BASE_URL` doit être accessible depuis le serveur FastAPI. `localhost` ne convient que si Ollama tourne dans le même conteneur/environnement.

## 3. Brancher le routeur dans app/main.py
Ajouter :
```
from app.chatbot_routes import router as chatbot_router
app.include_router(chatbot_router)
```
Si `main.py` est déjà dans le package `app`, l'import relatif peut être :
```
from .chatbot_routes import router as chatbot_router
app.include_router(chatbot_router)
```
Ne pas créer une deuxième instance FastAPI. Ajouter le routeur à l'instance `app` existante.

## 4. Ajouter le widget dans static/index.html
Dans `<head>` :
```
<link rel="stylesheet" href="/static/chef-ketchup-chatbot.css">
```
Juste avant `</body>` :
```
<div id="ck-chat-root"
     data-api="/api/chatbot"
     data-mascot="/static/assets/chef-ketchup-robot.webp"></div>
<script src="/static/chef-ketchup-chatbot.js" defer></script>
```
Le composant est fixé en bas à droite. Le panneau s'ouvre au-dessus du bouton flottant. Sur mobile, il s'adapte à la hauteur de l'écran.

## 5. Vérifications
- `GET /docs` : vérifier que `POST /api/chatbot` apparaît.
- `POST /api/chatbot` avec `{"message":"Quels sont vos plats sénégalais ?","language":"français"}`.
- Vérifier que le serveur peut atteindre Ollama et que `CHROMA_PATH` pointe vers une base persistante contenant `Restaurant_Chez_Ketchup`.

## Notes importantes
- Le notebook Colab n'est pas automatiquement un serveur de production. Une base sous `/content/chroma_db` disparaît avec le runtime ; placer la base dans un stockage persistant ou reconstruire l'index au déploiement.
- Render ne démarre pas automatiquement Ollama. Héberger Ollama séparément ou utiliser un endpoint Ollama distant et le renseigner dans `OLLAMA_BASE_URL`.
- Le code ne valide pas les paiements, ne crée pas de réservations et n'enregistre pas de commande. Les raccourcis sont des suggestions de questions.
- Le statut « En ligne » dans le widget est visuel ; pour un statut réel, ajouter un endpoint de santé.
- Les yeux clignotants sont un effet CSS stylisé superposé à la mascotte. Ce n'est pas une modification de l'image source.
