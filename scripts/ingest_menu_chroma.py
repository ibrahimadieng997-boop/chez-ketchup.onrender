
# # scripts/ingest_menu_chroma.py

# """
# Indexation du menu et des informations de Chez Ketchup
# dans ChromaDB avec les embeddings Ollama Cloud.

# Exécution depuis la racine :
# python -m scripts.ingest_menu_chroma
# """

# from app.chroma_store import add_documents, collection


# MENU_ITEMS = [
#     ("Plats sénégalais", "Thiébou Dieune", 4500, "Riz au poisson accompagné de légumes et d'une sauce tomate parfumée."),
#     ("Plats sénégalais", "Thiébou Guinar", 4500, "Riz cuisiné accompagné de poulet et de légumes."),
#     ("Plats sénégalais", "Thiébou Yapp", 5000, "Riz accompagné de viande mijotée et de légumes."),
#     ("Plats sénégalais", "Yassa Poulet", 4000, "Poulet mariné au citron et aux oignons, servi avec du riz."),
#     ("Plats sénégalais", "Yassa Dieune", 4500, "Poisson accompagné d'une sauce aux oignons, citron et moutarde."),
#     ("Plats sénégalais", "Mafé Viande", 4500, "Viande mijotée dans une sauce à l'arachide, servie avec du riz."),
#     ("Plats sénégalais", "Mafé Poulet", 4500, "Poulet mijoté dans une sauce onctueuse à l'arachide."),
#     ("Plats sénégalais", "Mafé Poisson", 5000, "Poisson servi avec une sauce à l'arachide et un accompagnement."),
#     ("Plats sénégalais", "Domoda Viande", 4000, "Sauce tomate légèrement acidulée avec viande et accompagnement."),
#     ("Plats sénégalais", "Domoda Poisson", 4500, "Poisson servi avec une sauce domoda et du riz."),
#     ("Plats sénégalais", "Soupou Kandia", 5000, "Sauce au gombo et au poisson, généralement servie avec du riz."),
#     ("Plats sénégalais", "Thiou Curry", 4500, "Plat mijoté en sauce avec viande ou poulet et légumes."),
#     ("Plats sénégalais", "Caldou", 5000, "Poisson accompagné d'une sauce légère aux légumes et citron."),
#     ("Plats sénégalais", "Thiébou Diaga", 5500, "Riz au poisson avec une garniture généreuse."),
#     ("Plats sénégalais", "Ndambe", 2500, "Haricots mijotés dans une sauce tomate et épices, servis seuls ou avec du pain."),
#     ("Plats sénégalais", "Thiéré / Couscous mil", 4000, "Couscous de mil accompagné d'une sauce et de légumes."),
#     ("Plats sénégalais", "Lakh", 1500, "Bouillie de mil servie avec une préparation lactée sucrée."),
#     ("Plats sénégalais", "Fondé", 1500, "Préparation traditionnelle à base de farine de mil et de lait caillé."),
#     ("Plats sénégalais", "Pastels au poisson (portion)", 2000, "Beignets farcis au poisson, servis avec une sauce."),
#     ("Plats sénégalais", "Fataya (portion)", 2000, "Petits chaussons frits garnis, servis avec une sauce."),

#     ("Dîner et grillades", "Poulet braisé", 4500, "Demi-poulet grillé, accompagnement au choix."),
#     ("Dîner et grillades", "Poulet braisé entier", 8500, "Poulet grillé à partager, avec accompagnements."),
#     ("Dîner et grillades", "Dibi viande", 5000, "Morceaux de viande grillés, oignons et moutarde."),
#     ("Dîner et grillades", "Dibi poulet", 4500, "Morceaux de poulet grillés et assaisonnés."),
#     ("Dîner et grillades", "Brochettes de bœuf", 3500, "Brochettes grillées, servies avec garniture."),
#     ("Dîner et grillades", "Brochettes de poulet", 3000, "Brochettes de poulet marinées et grillées."),
#     ("Dîner et grillades", "Steak-frites", 5000, "Steak grillé accompagné de frites."),
#     ("Dîner et grillades", "Burger classique", 3500, "Pain burger, steak, salade, tomate et sauce."),
#     ("Dîner et grillades", "Burger fromage", 4000, "Burger avec fromage et garniture."),
#     ("Dîner et grillades", "Sandwich viande", 3000, "Pain garni de viande, crudités et sauce."),
#     ("Dîner et grillades", "Sandwich poulet", 3000, "Pain garni de poulet et crudités."),
#     ("Dîner et grillades", "Chawarma poulet", 3000, "Galette garnie de poulet, crudités et sauce."),
#     ("Dîner et grillades", "Frites portion", 1500, "Pommes de terre frites."),
#     ("Dîner et grillades", "Salade composée", 2500, "Crudités et garniture selon disponibilité."),

#     ("Desserts", "Glace chocolat", 1500, "Deux boules de glace au chocolat."),
#     ("Desserts", "Glace vanille", 1500, "Deux boules de glace à la vanille."),
#     ("Desserts", "Glace mixte", 2000, "Assortiment de parfums selon disponibilité."),
#     ("Desserts", "Lakh", 1500, "Préparation de mil servie avec lait caillé sucré."),
#     ("Desserts", "Salade de fruits", 2000, "Fruits frais découpés, selon arrivage."),
#     ("Desserts", "Thiackry", 1500, "Couscous de mil au lait caillé sucré."),
#     ("Desserts", "Dégué", 1500, "Granulés de mil et lait caillé sucré."),
#     ("Desserts", "Crêpes sucrées", 2000, "Crêpes servies avec garniture sucrée."),
#     ("Desserts", "Fondant chocolat", 2500, "Dessert au chocolat servi en portion individuelle."),
# ]


# def main():

#     ids = []
#     documents = []
#     metadatas = []

#     # 1. Préparer les documents du menu
#     for i, (category, name, price, description) in enumerate(
#         MENU_ITEMS, start=1
#     ):
#         ids.append(f"menu-{i:03d}")

#         documents.append(
#             f"{name}. Catégorie : {category}. "
#             f"Prix de démonstration : {price} FCFA. "
#             f"Description : {description}"
#         )

#         metadatas.append({
#             "document_type": "menu_item",
#             "category": category,
#             "name": name,
#             "price_fcfa": price,
#             "currency": "FCFA",
#             "price_status": "demo_non_valide",
#             "source": "menu_chez_ketchup"
#         })

#     # 2. Ajouter les informations générales documentées
#     ids.append("restaurant-info-001")

#     documents.append(
#         "Chez Ketchup est un restaurant situé à Cité Alia Diène "
#         "n°19, Ouest Foire, Dakar, à côté de la Banque Islamique, "
#         "Tally Secondaire."
#     )

#     metadatas.append({
#         "document_type": "restaurant_info",
#         "source": "informations_restaurant"
#     })

#     # 3. Générer les embeddings et indexer dans ChromaDB
#     print("Génération des embeddings avec Ollama...")
#     add_documents(
#         ids=ids,
#         documents=documents,
#         metadatas=metadatas
#     )

#     # 4. Vérifier l'indexation
#     print("\nINDEXATION TERMINÉE")
#     print("-----------------------------")
#     print(f"Collection : {collection.name}")
#     print(f"Documents indexés : {len(ids)}")
#     print(f"Total dans ChromaDB : {collection.count()}")
#     print("-----------------------------")

#     print("Attention : les prix sont des prix de démonstration.")
#     print("Ils doivent être validés par le gérant.")


# if __name__ == "__main__":
"""
Indexation du menu de démonstration et des coordonnées de Chez Ketchup
dans ChromaDB avec les embeddings locaux BGE-M3.

Exécution depuis la racine du projet :
    python -m scripts.ingest_menu_chroma

IMPORTANT :
- Les embeddings sont générés par app.chroma_store.add_documents().
- app.chroma_store utilise BGE-M3 localement, pas Gemini Embeddings.
- Les coordonnées sont enregistrées dans trois documents distincts.
- Les IDs fixes rendent l'indexation réexécutable sans créer de doublons.
- Les prix du menu ci-dessous sont des prix de démonstration à valider.
"""

from app.chroma_store import add_documents, collection


# ---------------------------------------------------------------------
# MENU DE DÉMONSTRATION
# ---------------------------------------------------------------------

MENU_ITEMS = [
    ("Plats sénégalais", "Thiébou Dieune", 4500, "Riz au poisson accompagné de légumes et d'une sauce tomate parfumée."),
    ("Plats sénégalais", "Thiébou Guinar", 4500, "Riz cuisiné accompagné de poulet et de légumes."),
    ("Plats sénégalais", "Thiébou Yapp", 5000, "Riz accompagné de viande mijotée et de légumes."),
    ("Plats sénégalais", "Yassa Poulet", 4000, "Poulet mariné au citron et aux oignons, servi avec du riz."),
    ("Plats sénégalais", "Yassa Dieune", 4500, "Poisson accompagné d'une sauce aux oignons, citron et moutarde."),
    ("Plats sénégalais", "Mafé Viande", 4500, "Viande mijotée dans une sauce à l'arachide, servie avec du riz."),
    ("Plats sénégalais", "Mafé Poulet", 4500, "Poulet mijoté dans une sauce onctueuse à l'arachide."),
    ("Plats sénégalais", "Mafé Poisson", 5000, "Poisson servi avec une sauce à l'arachide et un accompagnement."),
    ("Plats sénégalais", "Domoda Viande", 4000, "Sauce tomate légèrement acidulée avec viande et accompagnement."),
    ("Plats sénégalais", "Domoda Poisson", 4500, "Poisson servi avec une sauce domoda et du riz."),
    ("Plats sénégalais", "Soupou Kandia", 5000, "Sauce au gombo et au poisson, généralement servie avec du riz."),
    ("Plats sénégalais", "Thiou Curry", 4500, "Plat mijoté en sauce avec viande ou poulet et légumes."),
    ("Plats sénégalais", "Caldou", 5000, "Poisson accompagné d'une sauce légère aux légumes et citron."),
    ("Plats sénégalais", "Thiébou Diaga", 5500, "Riz au poisson avec une garniture généreuse."),
    ("Plats sénégalais", "Ndambe", 2500, "Haricots mijotés dans une sauce tomate et épices, servis seuls ou avec du pain."),
    ("Plats sénégalais", "Thiéré / Couscous mil", 4000, "Couscous de mil accompagné d'une sauce et de légumes."),
    ("Plats sénégalais", "Lakh", 1500, "Bouillie de mil servie avec une préparation lactée sucrée."),
    ("Plats sénégalais", "Fondé", 1500, "Préparation traditionnelle à base de farine de mil et de lait caillé."),
    ("Plats sénégalais", "Pastels au poisson (portion)", 2000, "Beignets farcis au poisson, servis avec une sauce."),
    ("Plats sénégalais", "Fataya (portion)", 2000, "Petits chaussons frits garnis, servis avec une sauce."),

    ("Dîner et grillades", "Poulet braisé", 4500, "Demi-poulet grillé, accompagnement au choix."),
    ("Dîner et grillades", "Poulet braisé entier", 8500, "Poulet grillé à partager, avec accompagnements."),
    ("Dîner et grillades", "Dibi viande", 5000, "Morceaux de viande grillés, oignons et moutarde."),
    ("Dîner et grillades", "Dibi poulet", 4500, "Morceaux de poulet grillés et assaisonnés."),
    ("Dîner et grillades", "Brochettes de bœuf", 3500, "Brochettes grillées, servies avec garniture."),
    ("Dîner et grillades", "Brochettes de poulet", 3000, "Brochettes de poulet marinées et grillées."),
    ("Dîner et grillades", "Steak-frites", 5000, "Steak grillé accompagné de frites."),
    ("Dîner et grillades", "Burger classique", 3500, "Pain burger, steak, salade, tomate et sauce."),
    ("Dîner et grillades", "Burger fromage", 4000, "Burger avec fromage et garniture."),
    ("Dîner et grillades", "Sandwich viande", 3000, "Pain garni de viande, crudités et sauce."),
    ("Dîner et grillades", "Sandwich poulet", 3000, "Pain garni de poulet et crudités."),
    ("Dîner et grillades", "Chawarma poulet", 3000, "Galette garnie de poulet, crudités et sauce."),
    ("Dîner et grillades", "Frites portion", 1500, "Pommes de terre frites."),
    ("Dîner et grillades", "Salade composée", 2500, "Crudités et garniture selon disponibilité."),

    ("Desserts", "Glace chocolat", 1500, "Deux boules de glace au chocolat."),
    ("Desserts", "Glace vanille", 1500, "Deux boules de glace à la vanille."),
    ("Desserts", "Glace mixte", 2000, "Assortiment de parfums selon disponibilité."),
    ("Desserts", "Lakh", 1500, "Préparation de mil servie avec lait caillé sucré."),
    ("Desserts", "Salade de fruits", 2000, "Fruits frais découpés, selon arrivage."),
    ("Desserts", "Thiackry", 1500, "Couscous de mil au lait caillé sucré."),
    ("Desserts", "Dégué", 1500, "Granulés de mil et lait caillé sucré."),
    ("Desserts", "Crêpes sucrées", 2000, "Crêpes servies avec garniture sucrée."),
    ("Desserts", "Fondant chocolat", 2500, "Dessert au chocolat servi en portion individuelle."),
]


# ---------------------------------------------------------------------
# COORDONNÉES ET LIENS DOCUMENTÉS
# ---------------------------------------------------------------------

CONTACT_DOCUMENTS = [
    {
        "id": "restaurant-address-001",
        "document": (
            "ADRESSE DE CHEZ KETCHUP. "
            "Où se trouve Chez Ketchup ? Quelle est l'adresse du restaurant ? "
            "Comment aller chez Chez Ketchup ? Où êtes-vous situés ? "
            "Adresse : Cité Alia Diène n° 19, Ouest Foire, Dakar, Sénégal. "
            "Repères : à côté de la Banque Islamique, Tally Secondaire."
        ),
        "metadata": {
            "document_type": "restaurant_info",
            "info_type": "address",
            "source": "coordonnees_chez_ketchup",
        },
    },
    {
        "id": "restaurant-phones-001",
        "document": (
            "NUMÉROS DE TÉLÉPHONE DE CHEZ KETCHUP. "
            "Comment contacter ou appeler Chez Ketchup ? "
            "Téléphone 1 : +221 78 146 90 90. "
            "Téléphone 2 : +221 78 828 98 79. "
            "Téléphone 3 : +221 71 118 19 60."
        ),
        "metadata": {
            "document_type": "restaurant_info",
            "info_type": "phones",
            "source": "coordonnees_chez_ketchup",
        },
    },
    {
        "id": "restaurant-socials-001",
        "document": (
            "SITE INTERNET ET RÉSEAUX SOCIAUX DE CHEZ KETCHUP. "
            "Site de démonstration : https://chez-ketchup-dakar.onrender.com/ "
            "TikTok : https://www.tiktok.com/@boucherketchupofficiel "
            "Instagram : https://www.instagram.com/boucher_ketchup/?hl=fr"
        ),
        "metadata": {
            "document_type": "restaurant_info",
            "info_type": "social_links",
            "source": "coordonnees_chez_ketchup",
        },
    },
]


# ---------------------------------------------------------------------
# CONSTRUCTION DES DOCUMENTS
# ---------------------------------------------------------------------

def build_documents():
    """Construit les IDs, les textes et les métadonnées à indexer."""
    ids = []
    documents = []
    metadatas = []

    for index, (category, name, price, description) in enumerate(
        MENU_ITEMS, start=1
    ):
        ids.append(f"menu-{index:03d}")
        documents.append(
            f"Nom : {name}. "
            f"Catégorie : {category}. "
            f"Prix de démonstration : {price} FCFA. "
            f"Description : {description}"
        )
        metadatas.append({
            "document_type": "menu_item",
            "category": category,
            "name": name,
            "price_fcfa": price,
            "currency": "FCFA",
            "price_status": "demo_non_valide",
            "source": "menu_chez_ketchup",
        })

    for item in CONTACT_DOCUMENTS:
        ids.append(item["id"])
        documents.append(item["document"])
        metadatas.append(item["metadata"])

    return ids, documents, metadatas


# ---------------------------------------------------------------------
# VÉRIFICATION
# ---------------------------------------------------------------------

def verify_indexed_documents(expected_ids):
    """Vérifie la présence de tous les documents indexés."""
    result = collection.get(
        ids=expected_ids,
        include=["documents", "metadatas"],
    )

    found_ids = set(result.get("ids") or [])
    missing_ids = [doc_id for doc_id in expected_ids if doc_id not in found_ids]

    print("\nVÉRIFICATION DE L'INDEXATION")
    print("----------------------------")
    print(f"Documents attendus : {len(expected_ids)}")
    print(f"Documents retrouvés : {len(found_ids)}")

    if missing_ids:
        print("Documents manquants :", ", ".join(missing_ids))
        return False

    print("Tous les documents attendus sont présents.")
    return True


def verify_contact_documents():
    """Vérifie la présence des trois documents de coordonnées."""
    expected_ids = [item["id"] for item in CONTACT_DOCUMENTS]
    result = collection.get(
        ids=expected_ids,
        include=["documents", "metadatas"],
    )

    found = {
        doc_id: document
        for doc_id, document in zip(
            result.get("ids") or [],
            result.get("documents") or [],
        )
    }

    print("\nVÉRIFICATION DES COORDONNÉES")
    print("----------------------------")

    for doc_id in expected_ids:
        if doc_id not in found:
            print(f"MANQUANT - {doc_id}")
            continue
        print(f"OK - {doc_id}")

    return all(doc_id in found for doc_id in expected_ids)


# ---------------------------------------------------------------------
# EXÉCUTION
# ---------------------------------------------------------------------

def main():
    ids, documents, metadatas = build_documents()

    print("Indexation du menu et des coordonnées Chez Ketchup...")
    print(f"Collection ChromaDB : {collection.name}")
    print(f"Produits du menu : {len(MENU_ITEMS)}")
    print(f"Documents de coordonnées : {len(CONTACT_DOCUMENTS)}")
    print(f"Total à indexer : {len(ids)}")
    print("Modèle d'embeddings : celui configuré dans app.chroma_store (BGE-M3)")

    # add_documents utilise upsert avec les IDs fixes :
    # une nouvelle exécution met à jour les entrées existantes.
    add_documents(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
    )

    print("\nINDEXATION TERMINÉE")
    print("-------------------")
    print(f"Collection : {collection.name}")
    print(f"Documents traités : {len(ids)}")
    print(f"Total dans ChromaDB : {collection.count()}")

    if not verify_indexed_documents(ids):
        raise RuntimeError(
            "Certains documents attendus ne sont pas présents dans ChromaDB."
        )

    if not verify_contact_documents():
        raise RuntimeError(
            "L'indexation est incomplète : certains documents de coordonnées "
            "sont introuvables dans ChromaDB."
        )

    print("\nATTENTION")
    print("Les prix du menu sont des prix de démonstration.")
    print("Ils doivent être validés par le gérant avant toute utilisation réelle.")


if __name__ == "__main__":
    main()
