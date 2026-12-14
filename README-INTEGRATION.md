# Chez Ketchup — fichiers d'intégration navigation et chatbot

Ce dossier contient les fichiers à ajouter au dépôt GitHub. Il ne remplace pas votre application existante.

## Fichiers à copier

- `static/navigation.css` → `static/navigation.css`
- `static/navigation.js` → `static/navigation.js`
- `static/chef-ketchup-chatbot.css` → `static/chef-ketchup-chatbot.css`
- `static/chef-ketchup-chatbot.js` → `static/chef-ketchup-chatbot.js`
- `static/navigation-header.html` : fragment à insérer dans `static/index.html` à la place de l'ancien `<header class="topbar">...</header>`.
- `static/head-links-snippet.html` : ajouter ses deux liens dans le `<head>` de `static/index.html`, après `styles.css`.
- `static/index-bottom-snippet.html` : ajouter le conteneur chatbot et les scripts avant `</body>`. Ne charger `app.js` qu'une seule fois.
- `static/assets/chef-ketchup-robot.svg` → `static/assets/chef-ketchup-robot.svg`.
- `app/chatbot_routes.py` → `app/chatbot_routes.py`.

## Modification de app/main.py

Ajouter l'import :

```python
from .chatbot_routes import router as chatbot_router
```

Après la création de l'application FastAPI, ajouter :

```python
app.include_router(chatbot_router)
```

Ne créez pas une deuxième instance `FastAPI()` si votre application en possède déjà une.

## Attention aux identifiants

Le nouveau header utilise `ckMainNav` et `ckMenuToggle` pour éviter les doublons avec l'ancien menu. Le bouton Administration conserve `id="openAdmin"` pour rester compatible avec votre code actuel.

## Langues

Le sélecteur mémorise la langue et la synchronise avec le chatbot. Cette version ne traduit pas automatiquement tous les textes du site.

## Chatbot

Le endpoint `POST /api/chatbot` est une FAQ à mots-clés, pas encore un chatbot RAG avec Gemma/BGE-M3. Le corps attendu est :

```json
{"message":"Quelle est votre adresse ?","language":"fr"}
```

La réponse contient `answer`, `language` et `intent`.

## Vérifications après déploiement

- `/docs` doit afficher `POST /api/chatbot`.
- `/static/navigation.css` doit être accessible.
- `/static/navigation.js` doit être accessible.
- `/static/chef-ketchup-chatbot.js` doit être accessible.
- `/static/assets/chef-ketchup-robot.svg` doit afficher l'icône.

Conservez tous les autres fichiers de votre application (notamment `app.js`, `styles.css`, les modèles, les routes de commandes et de réservation).
