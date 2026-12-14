CHEZ KETCHUP AI — correction de lisibilité mobile

Remplacer dans le dépôt :
  static/chef-ketchup-chatbot.css
  static/chef-ketchup-chatbot.js

Correctifs :
- la zone des messages occupe l'espace restant et défile indépendamment ;
- après le premier message envoyé ou une action rapide, les trois raccourcis disparaissent ;
- le panneau mobile utilise davantage de hauteur disponible ;
- le champ de saisie reste visible en bas du panneau ;
- le menu long peut défiler dans la conversation sans écraser les autres éléments.

Aucun changement de backend/API requis.
Le index.html existant conserve les mêmes liens vers les fichiers CSS et JS.

Commandes :
  git add static/chef-ketchup-chatbot.css static/chef-ketchup-chatbot.js
  git commit -m "Improve Chef Ketchup AI message visibility on mobile"
  git push origin main
