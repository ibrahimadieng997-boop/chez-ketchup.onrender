"""
Chef Ketchup AI — version légère sans ChromaDB ni embeddings.

Le menu est lu directement depuis SQLAlchemy.
Les questions de liste/prix sont traitées localement sans appel Gemini.
Gemini Chat est utilisé uniquement pour les questions conversationnelles.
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
Si une information n'est pas dans le contexte, dis qu'elle doit être confirmée
auprès du restaurant. Ne demande jamais de code PIN, OTP ou mot de passe.
Sois chaleureux, professionnel et concis.
"""


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def detect_language(question: str, requested: str = "auto") -> str:
    requested = (requested or "auto").lower().strip()
    if requested in {"fr", "en", "wo"}:
        return requested

    q = _normalize(question)
    wolof_markers = ("sunu", "ndax", "lan la", "lekk", "jerejef", "fan la")
    english_markers = ("what", "where", "which", "how much", "hello", "thank you", "menu please")
    if any(term in q for term in wolof_markers):
        return "wo"
    if any(term in q for term in english_markers):
        return "en"
    return "fr"


def get_menu_items() -> list[dict[str, Any]]:
    """Lit les produits actifs directement dans SQL, sans ChromaDB."""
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


def _is_menu_list_question(question: str) -> bool:
    q = _normalize(question)
    terms = (
        "menu", "carte", "plat", "plats", "liste", "nom des",
        "proposez", "propose", "repas", "what dishes", "menu items",
        "full menu", "food", "lekk", "lekk yi",
    )
    return any(term in q for term in terms)


def _is_price_question(question: str) -> bool:
    q = _normalize(question)
    return any(term in q for term in ("prix", "combien", "tarif", "how much", "cost", "price"))


def _is_address_question(question: str) -> bool:
    q = _normalize(question)
    return any(term in q for term in ("adresse", "situe", "localisation", "where are you", "where is", "fan ngeen"))


def _is_phone_question(question: str) -> bool:
    q = _normalize(question)
    return any(term in q for term in ("telephone", "numero", "appeler", "contacter", "phone", "call"))


def _is_social_question(question: str) -> bool:
    q = _normalize(question)
    return any(term in q for term in ("instagram", "tiktok", "site web", "site internet", "website", "reseaux sociaux", "social media"))


def _format_menu(items: list[dict[str, Any]], language: str, include_prices: bool) -> str:
    if not items:
        return {
            "fr": "Le menu n'est pas encore renseigné. Veuillez contacter le restaurant.",
            "en": "The menu has not been added yet. Please contact the restaurant.",
            "wo": "Menu bi ñu ko ci sistem bi ba léegi. Jokkool ak restorã bi.",
        }[language]

    labels = {
        "fr": ("Voici les plats actuellement proposés par Chez Ketchup :", "Prix affiché"),
        "en": ("Here are the dishes currently listed by Chez Ketchup:", "Listed price"),
        "wo": ("Yii mooy lekk yi Chez Ketchup tëral :", "Njëg bi"),
    }
    heading, price_label = labels[language]
    grouped: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        grouped.setdefault(item["category"], []).append(item)

    lines = [heading]
    for category, category_items in grouped.items():
        lines.append(f"\n**{category}**")
        for item in category_items:
            line = f"• {item['name']}"
            if include_prices and item["price"] is not None:
                line += f" — {price_label}: {item['price']:,} FCFA".replace(",", " ")
            lines.append(line)
    if language == "fr":
        lines.append("\nLes prix affichés sont ceux enregistrés dans le menu et peuvent être confirmés auprès du restaurant.")
    elif language == "en":
        lines.append("\nPlease confirm listed prices with the restaurant.")
    else:
        lines.append("\nWóorlu njëg yi ak restorã bi.")
    return "\n".join(lines)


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


async def _generate_with_gemini(question: str, language: str, menu: list[dict[str, Any]]) -> str:
    if not GEMINI_API_KEY:
        raise RuntimeError("La variable GEMINI_API_KEY est absente.")

    menu_context = "\n".join(
        f"- {item['name']} | catégorie : {item['category']} | "
        f"description : {item['description']} | prix enregistré : {item['price']} FCFA"
        for item in menu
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

Menu actuellement enregistré en base SQL :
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
        "generationConfig": {"temperature": 0.2, "topP": 0.85, "maxOutputTokens": 700},
    }

    async with httpx.AsyncClient(timeout=GEMINI_TIMEOUT) as client:
        response = await client.post(
            url,
            json=payload,
            headers={"x-goog-api-key": GEMINI_API_KEY},
        )
        response.raise_for_status()
        data = response.json()

    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError("Gemini n'a retourné aucune réponse.")
    parts = candidates[0].get("content", {}).get("parts", [])
    answer = "\n".join(part.get("text", "") for part in parts if part.get("text"))
    if not answer.strip():
        raise RuntimeError("Gemini a retourné une réponse vide.")
    return answer.strip()


async def generate_rag_answer(question: str, language: str = "auto") -> dict[str, Any]:
    question = (question or "").strip()
    if not question:
        return {"answer": "Veuillez saisir une question.", "sources": [], "retrieved_count": 0, "language": "fr"}

    lang = detect_language(question, language)

    # Menu, liste des plats et prix : réponse SQL déterministe, aucun appel Gemini.
    if _is_menu_list_question(question):
        items = get_menu_items()
        answer = _format_menu(items, lang, include_prices=_is_price_question(question))
        return {
            "answer": answer,
            "sources": ["SQL:Product"],
            "retrieved_count": len(items),
            "language": lang,
        }

    # Coordonnées : réponses directes, sans API externe.
    contact_answer = _format_contact(question, lang)
    if contact_answer:
        return {
            "answer": contact_answer,
            "sources": ["Chez Ketchup - informations de contact"],
            "retrieved_count": 1,
            "language": lang,
        }

    # Pour les autres questions, Gemini Chat reçoit le contexte SQL.
    menu = get_menu_items()
    answer = await _generate_with_gemini(question, lang, menu)
    return {
        "answer": answer,
        "sources": ["SQL:Product", "Gemini Chat"],
        "retrieved_count": len(menu),
        "language": lang,
    }


async def check_ollama():
    """Compatibilité avec les anciens contrôles de santé : renvoie l'état de Gemini."""
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY manquante")
    return {"models": [{"name": GEMINI_CHAT_MODEL}]}
