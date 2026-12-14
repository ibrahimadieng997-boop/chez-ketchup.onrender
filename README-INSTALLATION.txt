CHEZ KETCHUP AI — correctif définitif du zoom au focus sur mobile

Cause probable observée dans la vidéo :
Le champ de saisie du chatbot avait une taille de police inférieure à 16 px.
Sur Safari iPhone/iOS, le navigateur agrandit automatiquement la page lorsqu'un champ de saisie a une police trop petite.

Fichier à remplacer :
  static/chef-ketchup-chatbot.css

Correctif :
- police du champ de saisie fixée à 16 px (y compris au focus) ;
- suppression de toute transformation visuelle du champ au focus ;
- réglage de text-size-adjust pour éviter un agrandissement automatique du texte du widget ;
- le zoom manuel d'accessibilité du navigateur reste autorisé.

Aucune modification de main.py, rag_service.py, chatbot_routes.py, requirements.txt ou du JavaScript n'est nécessaire.
Le meta viewport existant dans index.html (width=device-width, initial-scale=1) est déjà adapté.

Commandes :
  git add static/chef-ketchup-chatbot.css
  git commit -m "Fix mobile chatbot input auto zoom"
  git push origin main

Après déploiement :
1. Fermer les anciens onglets du site.
2. Ouvrir le site à nouveau sur le téléphone.
3. Toucher le champ, saisir un message, puis envoyer avec le bouton flèche.
La page ne doit plus s'agrandir automatiquement à la prise de focus.
