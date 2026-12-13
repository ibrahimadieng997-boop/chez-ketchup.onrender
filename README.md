# Chez Ketchup — menu QR, commandes et administration

Application responsive : HTML/CSS/JavaScript, FastAPI, SQLAlchemy, PostgreSQL ou SQLite, espace administrateur, commandes, réservations et QR Codes de table.

## Lancer en local
1. Python 3.11+ : `python -m venv .venv`
2. Windows : `.venv\Scripts\activate` ; Linux/WSL : `source .venv/bin/activate`
3. `pip install -r requirements.txt`
4. Copier `.env.example` vers `.env`, puis définir un SECRET_KEY et un mot de passe administrateur forts.
5. Pour un test SQLite, garder `DATABASE_URL=sqlite:///./chez_ketchup.db`.
6. `uvicorn app.main:app --reload`

Site : http://127.0.0.1:8000 · Admin : http://127.0.0.1:8000/admin · API : http://127.0.0.1:8000/docs

## PostgreSQL avec Docker
Configurer `.env` (POSTGRES_PASSWORD, SECRET_KEY, ADMIN_USERNAME, ADMIN_PASSWORD, PUBLIC_BASE_URL), puis `docker compose up --build -d`.

## Paiements fournis par le porteur du projet
- Wave : QR Code fourni dans `static/assets/wave_qr.png` (extrait du PDF transmis).
- Orange Money : numéro communiqué 77 282 92 34.
- Les commandes payées par Wave/Orange Money sont enregistrées en statut `a_verifier`. L'administrateur vérifie le transfert réel avant de choisir `paye`.
- Ce projet n'encaisse pas automatiquement les paiements et n'interroge pas les API Wave/Orange Money. Pour l'automatisation, il faut un compte marchand éligible, les contrats et identifiants API officiels, puis développer les webhooks côté serveur. Ne jamais collecter PIN ou OTP.

## QR Codes des tables
Après déploiement HTTPS : `python generate_table_qr.py --base-url https://votre-domaine.sn --tables 15`. Chaque QR pointe vers `/?table=N`. L'endpoint admin `/api/tables/{number}/qr` est également disponible.

## Avant mise en production
- Remplacer les plats, photos et tarifs de démonstration par la carte validée par Chez Ketchup.
- Changer impérativement les secrets et identifiants par défaut.
- Configurer HTTPS, sauvegardes PostgreSQL, journalisation, limitation de débit, migrations Alembic et tests automatisés.
- Vérifier le flux de paiement avec le restaurant et les prestataires.
- Confirmer l'autorisation du restaurant pour utiliser son nom, ses photos et ses coordonnées.
- Faire valider les QR codes finaux sur les appareils réels avant impression.

Ce dépôt est une base de démonstration à valider et durcir avant usage commercial.


## Carte de démonstration ajoutée

Les six photos fournies sont intégrées dans `static/assets/food/` et associées à :
1. Thiébou Dieune
2. Domoda
3. Thiébou Guinar
4. Soupou Kandia
5. Yassa Dieune
6. Thiébou Diaga

Autres catégories proposées :
- Plats sénégalais : Mafé viande, Yassa Poulet, Caldou, Thiou Curry, Riz au poisson blanc, Ndambe, Fondé, Lakh.
- Dîner & grillades : Dibi Mouton, Dibi Poulet, Poulet Braisé, Poisson Braisé, Brochettes de viande, Brochettes de poulet, Côtelettes grillées, Hamburger maison, Sandwich viande, Omelette garnie.
- Desserts : Thiakry/Dégué, Salade de fruits, Crêpes maison, Glace, Mousse au chocolat, Banane caramélisée, Salade de mangue.

**Important :** tous les prix ajoutés sont des exemples indicatifs, non confirmés par Chez Ketchup. Les photos des autres plats utilisent des liens d'illustration et doivent être remplacées par les photos réelles du restaurant. Les plats et prix définitifs doivent être validés par le gérant.

Pour ajouter les nouveaux plats dans une base existante, configure `SEED_DEMO=true` au prochain démarrage. Le script ajoute les noms manquants sans écraser les prix déjà personnalisés. Remets ensuite `SEED_DEMO=false` en production.


## Menu enrichi — version photos client

Les six photographies transmises ont été ajoutées localement dans `static/assets/food/` et reliées aux six plats demandés : Thiébou Dieune, Domoda, Thiébou Guinar, Soupou Kandia, Yassa Dieune et Thiébou Diaga.

Le menu de démonstration propose aussi des plats sénégalais, des grillades pour le dîner et des desserts. Les prix sont purement indicatifs et doivent être confirmés par le gérant. Les photos des plats additionnels proviennent d'images d'illustration en ligne ; remplace-les par les photos officielles du restaurant avant la mise en production.

Pour injecter les plats dans une base déjà existante, démarre temporairement avec `SEED_DEMO=true` (variable à ajouter à l'environnement Render), puis repasse à `false` après vérification. Les nouveaux produits sont ajoutés sans modifier les prix des produits existants.
