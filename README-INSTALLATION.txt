CHEZ KETCHUP AI — fichiers d'interface

Fichiers à placer dans le dépôt :
  static/chef-ketchup-chatbot.css
  static/chef-ketchup-chatbot.js

Le index.html actuellement présent dans votre projet référence déjà ces deux chemins :
  /static/chef-ketchup-chatbot.css
  /static/chef-ketchup-chatbot.js
et le conteneur #ck-chat-root avec data-api="/api/chatbot".

Vérifiez que cette image existe dans le dépôt :
  static/assets/chef-ketchup-robot.webp

Le JavaScript conserve l'API existante :
  POST /api/chatbot
  JSON envoyé : {"message": "...", "language": "fr|wo|en"}
  JSON attendu : {"answer": "..."}

Aucune modification de main.py, rag_service.py ou requirements.txt n'est nécessaire pour cette interface si ces routes API fonctionnent déjà.

Après ajout :
  git add static/chef-ketchup-chatbot.css static/chef-ketchup-chatbot.js
  git commit -m "Add premium Chef Ketchup AI chatbot interface"
  git push origin main

Puis vérifier le site en navigation privée et sur téléphone. Le panneau s'ouvre automatiquement à la première visite ; le bouton flottant reste disponible après fermeture.
