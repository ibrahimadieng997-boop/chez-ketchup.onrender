from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api", tags=["Chef Ketchup AI"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    language: str = "fr"


FAQ = {
    "fr": {
        "greeting": "Bonjour et bienvenue chez Chez Ketchup ! Je suis votre assistant. Que souhaitez-vous savoir ?",
        "menu": "Nous proposons des plats sénégalais, des grillades, des desserts et plusieurs spécialités. Consultez notre carte sur le site.",
        "order": "Pour commander, consultez notre carte, ajoutez vos plats au panier puis validez votre commande.",
        "reservation": "Pour réserver une table, remplissez le formulaire de réservation disponible sur notre site.",
        "address": "Nous sommes à Cité Alia Diène n°19, Ouest Foire, Dakar, à côté de la Banque Islamique, Tally Secondaire.",
        "contact": "Vous pouvez nous joindre aux numéros : +221 78 146 90 90, +221 78 828 98 79 ou +221 71 118 19 60.",
        "payment": "Les moyens de paiement proposés sont Wave, Orange Money et les espèces au restaurant. Vérifiez les instructions affichées lors de votre commande.",
        "default": "Je peux vous renseigner sur notre menu, les commandes, les réservations, l'adresse, les contacts et les paiements."
    },
    "en": {
        "greeting": "Hello and welcome to Chez Ketchup! I am your restaurant assistant. How can I help you?",
        "menu": "We offer Senegalese dishes, grilled food, desserts and other specialties. Please check our digital menu.",
        "order": "To order, browse the menu, add your dishes to the cart and confirm your order.",
        "reservation": "To book a table, complete the reservation form available on our website.",
        "address": "We are located at Cité Alia Diène No. 19, Ouest Foire, Dakar, next to Banque Islamique.",
        "contact": "Contact us at +221 78 146 90 90, +221 78 828 98 79 or +221 71 118 19 60.",
        "payment": "Available payment methods include Wave, Orange Money and cash at the restaurant. Check the instructions during checkout.",
        "default": "I can help you with our menu, orders, reservations, address, contact details and payments."
    },
    "wo": {
        "greeting": "Asalaam maalekum! Dalal ak jàmm ci Chez Ketchup. Lan nga bëgg xam?",
        "menu": "Am nañu lekk yu bari, ceeb, grillades ak dessert. Xoolal sunu menu ci site bi.",
        "order": "Ngir jënd, seetal menu bi, fal li nga bëgg, def ko ci panier bi te wóorloo sa commande.",
        "reservation": "Ngir réserver, dugal sa tur ak sa nimero ci formulaire réservation bi ci sunu site.",
        "address": "Nu ngi Ouest Foire, Dakar, Cité Alia Diène numéro 19, jege Banque Islamique.",
        "contact": "Man nga nu woo ci +221 78 146 90 90, +221 78 828 98 79 walla +221 71 118 19 60.",
        "payment": "Man nga fay ak Wave, Orange Money walla xaalis ci restaurant bi.",
        "default": "Man naa la dimbali ci menu, commande, réservation, adresse, contact ak paiement."
    }
}


def detect_intent(message: str) -> str:
    text = message.lower().strip()
    intents = {
        "greeting": ["bonjour", "salut", "hello", "hi", "salam", "asalaam", "maalekum"],
        "menu": ["menu", "carte", "plat", "plats", "repas", "manger", "food", "ceeb", "lekk"],
        "order": ["commande", "commander", "acheter", "order", "delivery", "livraison"],
        "reservation": ["réservation", "reservation", "réserver", "reserver", "table", "booking"],
        "address": ["adresse", "où", "situez", "localisation", "location", "where", "foire"],
        "contact": ["contact", "téléphone", "telephone", "numéro", "numero", "appeler", "phone"],
        "payment": ["payer", "paiement", "wave", "orange money", "payment", "argent", "fay"]
    }
    for intent, keywords in intents.items():
        if any(keyword in text for keyword in keywords):
            return intent
    return "default"


@router.post("/chatbot")
async def chatbot(request: ChatRequest):
    language = request.language.lower()
    if language not in FAQ:
        language = "fr"
    intent = detect_intent(request.message)
    return {
        "answer": FAQ[language].get(intent, FAQ[language]["default"]),
        "language": language,
        "intent": intent
    }
