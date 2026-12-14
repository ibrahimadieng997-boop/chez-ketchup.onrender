"""
Chef Ketchup AI — architecture légère SQL + Gemini Chat.

Menu, prix, descriptions, catégories et budget sont traités directement depuis SQL.
Les coordonnées sont servies directement. Gemini Chat intervient pour les échanges
conversationnels et recommandations qui nécessitent une formulation naturelle.
Aucun ChromaDB ni modèle d'embeddings local.
"""

import logging
import os
import re
import unicodedata
from typing import Any

import httpx
from sqlalchemy import select

from .database import SessionLocal
from .models import Product

logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite").strip()
GEMINI_TIMEOUT = float(os.getenv("GEMINI_TIMEOUT", "35"))

RESTAURANT_INFO = {
    "address": (
        "Cité Alia Diène n° 19, Ouest Foire, Dakar, Sénégal. "
        "Repère : à côté de la Banque Islamique, Tally Secondaire."
    ),
    "phones": [
        "+221 78 146 90 90",
        "+221 78 828 98 79",
        "+221 71 118 19 60",
    ],
    "tiktok": "https://www.tiktok.com/@boucherketchupofficiel",
    "instagram": "https://www.instagram.com/boucher_ketchup/?hl=fr",
    "website": "https://chez-ketchup-dakar.onrender.com/",
}

SYSTEM_PROMPT = """
Tu es Chef Ketchup AI, l'assistant officiel du restaurant Chez Ketchup à Dakar.
Réponds dans la langue demandée : français, anglais ou wolof.
Utilise uniquement le contexte fourni pour les informations propres au restaurant.
N'invente jamais de plats, prix, horaires, disponibilité, moyens de paiement,
conditions de livraison ou réservations.
Les prix et descriptions issus de SQL sont les seules valeurs fiables.
Si une information n'est pas dans le contexte, dis qu'elle doit être confirmée
auprès du restaurant. Ne demande jamais de code PIN, OTP ou mot de passe.
Sois chaleureux, professionnel et concis.
"""


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", (text or "").lower())
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def detect_language(question: str, requested: str = "auto") -> str:
    requested = (requested or "auto").lower().strip()
    if requested in {"fr", "en", "wo"}:
        return requested
    q = _normalize(question)
    wolof_markers = ("sunu", "ndax", "lan la", "lekk", "jerejef", "fan la", "ngeen")
    english_markers = ("what", "where", "which", "how much", "hello", "thank you", "menu please")
    if any(term in q for term in wolof_markers):
        return "wo"
    if any(term in q for term in english_markers):
        return "en"
    return "fr"


def get_menu_items() -> list[dict[str, Any]]:
    """Lit les produits actifs directement dans SQLAlchemy."""
    db = SessionLocal()
    try:
        products = db.scalars(
            select(Product)
            .where(Product.available.is_(True))
            .order_by(Product.category.asc(), Product.name.asc())
        ).all()
        return [
            {
                "id": product.id,
                "name": product.name,
                "description": product.description or "",
                "category": product.category or "Autres",
                "price": product.price,
                "image_url": product.image_url or "",
            }
            for product in products
        ]
    finally:
        db.close()


def _extract_budget(question: str) -> int | None:
    """Reconnaît 3000, 3 000, 3.000 ou 3 000 FCFA/CFA."""
    q = _normalize(question)
    patterns = [
        r"(?:budget|maximum|max|moins de|jusqu'a|au plus|under|within|for)\s*(?:de|of)?\s*([0-9][0-9\s.,]*)\s*(?:fcfa|cfa|f)?",
        r"([0-9][0-9\s.,]*)\s*(?:fcfa|cfa)\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, q)
        if match:
            digits = re.sub(r"\D", "", match.group(1))
            if digits:
                value = int(digits)
                # Évite de traiter un petit nombre de portions comme un budget.
                if value >= 100:
                    return value
    return None


def _category_for_question(question: str, items: list[dict[str, Any]]) -> str | None:
    q = _normalize(question)
    # Match category labels already present in SQL, not an invented category list.
    for category in sorted({str(x["category"]) for x in items}, key=len, reverse=True):
        if _normalize(category) in q:
            return category
    aliases = {
        "dessert": ("dessert", "desserts", "sucre", "glace", "thiakry", "degue"),
        "diner": ("grillade", "grillades", "diner", "dibi", "brochette"),
        "plats senegalais": ("plat senegalais", "plats senegalais", "cuisine senegalaise"),
    }
    for category, terms in aliases.items():
        if any(term in q for term in terms):
            found = next((c for c in {str(x["category"]) for x in items}
                          if _normalize(c) == _normalize(category)), None)
            if found:
                return found
            # Common category label variants from the current restaurant menu.
            if category == "plats senegalais":
                found = next((c for c in {str(x["category"]) for x in items}
                              if "senegal" in _normalize(c)), None)
                if found:
                    return found
            if category == "diner":
                found = next((c for c in {str(x["category"]) for x in items}
                              if "grillade" in _normalize(c) or "diner" in _normalize(c)), None)
                if found:
                    return found
    return None


def _is_menu_list_question(question: str) -> bool:
    q = _normalize(question)
    terms = (
        "menu", "carte", "plat", "plats", "liste", "nom des", "proposez",
        "propose", "repas", "what dishes", "menu items", "full menu", "food",
        "lekk", "lekk yi", "dessert", "desserts",
    )
    return any(term in q for term in terms)


def _is_price_question(question: str) -> bool:
    q = _normalize(question)
    return any(term in q for term in ("prix", "combien", "tarif", "cout", "how much", "cost", "price", "tarifs"))


def _is_description_question(question: str) -> bool:
    q = _normalize(question)
    return any(term in q for term in ("description", "compose", "composition", "ingredients", "ingredient", "what is in", "c'est quoi"))


def _is_address_question(question: str) -> bool:
    q = _normalize(question)
    return any(term in q for term in ("adresse", "situe", "localisation", "where are you", "where is", "fan ngeen"))


def _is_phone_question(question: str) -> bool:
    q = _normalize(question)
    return any(term in q for term in ("telephone", "numero", "appeler", "contacter", "phone", "call"))


def _is_social_question(question: str) -> bool:
    q = _normalize(question)
    return any(term in q for term in ("instagram", "tiktok", "site web", "site internet", "website", "reseaux sociaux", "social media"))


def _format_menu(items: list[dict[str, Any]], language: str,
                 include_prices: bool = False, include_descriptions: bool = False) -> str:
    if not items:
        return {
            "fr": "Aucun produit disponible ne correspond à votre demande.",
            "en": "No available products match your request.",
            "wo": "Amul lekk bu méngook sa laaj.",
        }[language]

    headings = {
        "fr": "Voici les produits disponibles chez Chez Ketchup :",
        "en": "Here are the available items at Chez Ketchup:",
        "wo": "Yii ay lekk yu am ci Chez Ketchup:",
    }
    price_label = {"fr": "Prix", "en": "Price", "wo": "Njëg"}
    grouped: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        grouped.setdefault(str(item["category"]), []).append(item)

    lines = [headings[language]]
    for category, category_items in grouped.items():
        lines.append(f"\n**{category}**")
        for item in category_items:
            line = f"• {item['name']}"
            if include_prices:
                if item["price"] is None:
                    line += " — prix à confirmer" if language == "fr" else " — price to confirm"
                else:
                    try:
                        price = f"{float(item['price']):,.0f}".replace(",", " ")
                    except (TypeError, ValueError):
                        price = str(item["price"])
                    line += f" — {price_label[language]} : {price} FCFA"
            if include_descriptions and item["description"]:
                line += f"\n  {item['description']}"
            lines.append(line)
    return "\n".join(lines)


def _format_budget(items: list[dict[str, Any]], budget: int, language: str) -> str:
    eligible = []
    for item in items:
        try:
            price = float(item["price"])
        except (TypeError, ValueError):
            continue
        if price <= budget:
            eligible.append(item)

    eligible.sort(key=lambda x: (float(x["price"]), _normalize(x["name"])))
    if not eligible:
        return {
            "fr": f"Aucun produit avec un prix renseigné ne correspond à votre budget de {budget:,} FCFA.".replace(",", " "),
            "en": f"No item with a listed price fits your budget of {budget:,} FCFA.".replace(",", " "),
            "wo": f"Amul lekk bu tollook sa budget {budget:,} FCFA.".replace(",", " "),
        }[language]

    heading = {
        "fr": f"Voici les produits disponibles avec un budget maximum de {budget:,} FCFA :",
        "en": f"Here are the available items within your budget of {budget:,} FCFA:",
        "wo": f"Yii ay lekk yu tollook sa budget {budget:,} FCFA:",
    }[language].replace(",", " ")
    return heading + "\n\n" + _format_menu(
        eligible, language, include_prices=True, include_descriptions=False
    )


def _format_contact(question: str, language: str) -> str | None:
    if _is_address_question(question):
        address = RESTAURANT_INFO["address"]
        if language == "en":
            return f"Chez Ketchup is located at: {address}"
        if language == "wo":
            return f"Adrees bi: {address}"
        return f"Voici l'adresse de Chez Ketchup : {address}"
    if _is_phone_question(question):
        numbers = "\n".join(f"• {number}" for number in RESTAURANT_INFO["phones"])
        if language == "en":
            return f"You can contact Chez Ketchup at:\n{numbers}"
        if language == "wo":
            return f"Man ngeen jot Chez Ketchup ci:\n{numbers}"
        return f"Vous pouvez contacter Chez Ketchup aux numéros suivants :\n{numbers}"
    if _is_social_question(question):
        links = (
            f"Site : {RESTAURANT_INFO['website']}\n"
            f"Instagram : {RESTAURANT_INFO['instagram']}\n"
            f"TikTok : {RESTAURANT_INFO['tiktok']}"
        )
        if language == "en":
            return f"Here are the restaurant's online links:\n{links}"
        if language == "wo":
            return f"Yii ay liens yu Chez Ketchup:\n{links}"
        return f"Voici les liens de Chez Ketchup :\n{links}"
    return None


async def _generate_with_gemini(question: str, language: str,
                                menu: list[dict[str, Any]]) -> str:
    if not GEMINI_API_KEY:
        raise RuntimeError("La variable GEMINI_API_KEY est absente.")
    menu_context = "\n".join(
        f"- {x['name']} | catégorie : {x['category']} | description : {x['description']} "
        f"| prix SQL : {x['price']} FCFA"
        for x in menu
    ) or "Aucun produit actif enregistré."
    contact_context = (
        f"Adresse : {RESTAURANT_INFO['address']}\n"
        f"Téléphones : {', '.join(RESTAURANT_INFO['phones'])}\n"
        f"Site : {RESTAURANT_INFO['website']}\n"
        f"Instagram : {RESTAURANT_INFO['instagram']}\n"
        f"TikTok : {RESTAURANT_INFO['tiktok']}"
    )
    language_name = {"fr": "français", "en": "anglais", "wo": "wolof"}[language]
    prompt = f"""
Langue de réponse : {language_name}

Informations vérifiées du restaurant :
{contact_context}

Menu SQL (les prix et descriptions sont des données exactes ; ne les modifie pas) :
{menu_context}

Question du client :
{question}

Réponds sans inventer de faits. Si le contexte ne suffit pas, indique-le.
"""
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_CHAT_MODEL}:generateContent"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.1,
            "topP": 0.8,
            "maxOutputTokens": 700,
        },
    }
    async with httpx.AsyncClient(timeout=GEMINI_TIMEOUT) as client:
        response = await client.post(
            url, json=payload, headers={"x-goog-api-key": GEMINI_API_KEY}
        )
        response.raise_for_status()
        data = response.json()

    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError("Gemini n'a retourné aucune réponse.")
    parts = candidates[0].get("content", {}).get("parts", [])
    answer = "\n".join(p.get("text", "") for p in parts if p.get("text"))
    if not answer.strip():
        raise RuntimeError("Gemini a retourné une réponse vide.")
    return answer.strip()


async def generate_rag_answer(question: str, language: str = "auto") -> dict[str, Any]:
    question = (question or "").strip()
    if not question:
        return {
            "answer": "Veuillez saisir une question.",
            "sources": [],
            "retrieved_count": 0,
            "language": "fr",
        }

    lang = detect_language(question, language)
    items = get_menu_items()

    # 1. Le budget doit être traité AVANT la détection générique du menu.
    budget = _extract_budget(question)
    category = _category_for_question(question, items)
    if budget is not None:
        candidates = [x for x in items if category is None or x["category"] == category]
        answer = _format_budget(candidates, budget, lang)
        return {
            "answer": answer,
            "sources": ["SQL:Product"],
            "retrieved_count": len(candidates),
            "language": lang,
        }

    # 2. Questions déterministes sur le menu, les catégories, les prix et descriptions.
    if _is_menu_list_question(question) or _is_price_question(question) or _is_description_question(question):
        filtered = [x for x in items if category is None or x["category"] == category]
        answer = _format_menu(
            filtered,
            lang,
            include_prices=_is_price_question(question),
            include_descriptions=_is_description_question(question),
        )
        return {
            "answer": answer,
            "sources": ["SQL:Product"],
            "retrieved_count": len(filtered),
            "language": lang,
        }

    # 3. Coordonnées : aucune API externe.
    contact_answer = _format_contact(question, lang)
    if contact_answer:
        return {
            "answer": contact_answer,
            "sources": ["Chez Ketchup - informations de contact"],
            "retrieved_count": 1,
            "language": lang,
        }

    # 4. Conversation naturelle : Gemini Chat avec contexte SQL.
    answer = await _generate_with_gemini(question, lang, items)
    return {
        "answer": answer,
        "sources": ["SQL:Product", "Gemini Chat"],
        "retrieved_count": len(items),
        "language": lang,
    }


async def check_ollama():
    """Compatibilité avec les anciens contrôles de santé ; vérifie la configuration Gemini."""
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY manquante")
    return {"models": [{"name": GEMINI_CHAT_MODEL}]}
