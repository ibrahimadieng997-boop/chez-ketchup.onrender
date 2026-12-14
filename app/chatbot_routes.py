"""Endpoint FAQ de démarrage pour Chef Ketchup AI.
Ce module fonctionne sans RAG, Ollama ni clé API. Il ne s'agit pas encore
 d'un modèle génératif : les réponses sont limitées aux informations vérifiées.
"""
import unicodedata
from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api", tags=["Chef Ketchup AI"])

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    language: str = Field(default="français", max_length=20)

class ChatResponse(BaseModel):
    reply: str
    mode: str = "faq"

CONTACTS = "+221 78 146 90 90, +221 78 828 98 79 ou +221 71 118 19 60"
ADDRESS = "Cité Alia Diène n°19, Ouest Foire, Dakar, à côté de la Banque Islamique, Tally Secondaire."

MESSAGES = {
    "fr": {
        "hello": "Bonjour et bienvenue chez Chez Ketchup ! Je suis Chef Ketchup AI. Que souhaitez-vous savoir ?",
        "menu": "Vous pouvez consulter les plats et leurs prix directement dans la rubrique « La carte » de cette application. La disponibilité doit être confirmée par le restaurant.",
        "order": "Pour commander : ouvrez « La carte », ajoutez les plats à votre panier, puis validez votre commande. L'équipe du restaurant doit ensuite la confirmer.",
        "reservation": "Pour demander une réservation, utilisez le formulaire « Réservation » sur cette page. Votre demande devra être confirmée par l'équipe.",
        "address": f"Nous sommes situés au : {ADDRESS}",
        "contact": f"Vous pouvez joindre l'équipe au {CONTACTS}.",
        "payment": "L'application propose Wave, Orange Money et le paiement en espèces au restaurant. Pour Wave, vérifiez toujours le nom du bénéficiaire avant tout envoi. Ne communiquez jamais votre code PIN ou OTP. Le paiement est vérifié par l'équipe.",
        "unknown": f"Je ne dispose pas encore de cette information. Pour une réponse fiable, contactez directement l'équipe : {CONTACTS}. Je ne peux pas confirmer une commande, une réservation ou un paiement.",
    },
    "en": {
        "hello": "Hello and welcome to Chez Ketchup! I'm Chef Ketchup AI. What would you like to know?",
        "menu": "You can view dishes and prices in the Menu section of this app. Availability must be confirmed by the restaurant.",
        "order": "To order, open the Menu, add dishes to your cart, then submit your order. The restaurant team must confirm it.",
        "reservation": "To request a table, use the Reservation form on this page. The team must confirm your request.",
        "address": f"Our address is: {ADDRESS}",
        "contact": f"You can contact the team at {CONTACTS}.",
        "payment": "The app offers Wave, Orange Money and cash at the restaurant. For Wave, always verify the recipient's name before sending money. Never share your PIN or OTP. The team verifies payments.",
        "unknown": f"I don't have verified information about that yet. Please contact the team: {CONTACTS}. I cannot confirm an order, reservation or payment.",
    },
    "wo": {
        "hello": "Nanga def! Dalal ak jàmm ci Chez Ketchup. Man laa di Chef Ketchup AI. Lan nga bëgg xam?",
        "menu": "Nga mën a seet lekk yi ak seen njëg ci wàll wi ñuy wax « La carte ». Restaurant bi moo wara dëggal ne lekk bi am na.",
        "order": "Ngir jënd: ubbi « La carte », tànn lekk yi, yokk leen ci panier bi, te yónnee sa commande. Équipe restaurant bi dina ko dëggal.",
        "reservation": "Ngir bëgg a réserver, jëfandikoo formulaire « Réservation » ci xët wii. Équipe bi dina dëggal sa kër.",
        "address": f"Nu ngi fi: {ADDRESS}",
        "contact": f"Mën nga woo équipe bi ci: {CONTACTS}.",
        "payment": "Mën nga fay ak Wave, Orange Money walla xaalis ci restaurant bi. Bu dee Wave, seetlu turu ki ngay yónnee xaalis. Bul joxe sa code PIN walla OTP. Équipe bi moo di seet paiement bi.",
        "unknown": f"Amuma xibaar bu wóor ci loolu léegi. Woo équipe bi: {CONTACTS}. Man mënuma dëggal commande, réservation walla paiement.",
    },
}

def _normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.lower())
    return "".join(ch for ch in value if not unicodedata.combining(ch))

def _intent(message: str) -> str:
    q = _normalize(message)
    if any(w in q for w in ("bonjour", "salut", "hello", "salam", "nanga def", "bonsoir")):
        return "hello"
    if any(w in q for w in ("menu", "carte", "plat", "prix", "tarif", "manger")):
        return "menu"
    if any(w in q for w in ("commande", "commander", "panier", "acheter")):
        return "order"
    if any(w in q for w in ("reservation", "réservation", "reserver", "réserver", "table")):
        return "reservation"
    if any(w in q for w in ("adresse", "localisation", "situe", "trouver", "où", "ou etes")):
        return "address"
    if any(w in q for w in ("contact", "telephone", "téléphone", "appeler", "numero", "numéro")):
        return "contact"
    if any(w in q for w in ("payer", "paiement", "wave", "orange money", "espece", "espèce")):
        return "payment"
    return "unknown"

@router.post("/chatbot", response_model=ChatResponse)
def chatbot_endpoint(payload: ChatRequest):
    lang = payload.language.strip().lower()
    if lang in ("en", "anglais", "english"):
        lang = "en"
    elif lang in ("wo", "wolof"):
        lang = "wo"
    else:
        lang = "fr"
    intent = _intent(payload.message)
    return ChatResponse(reply=MESSAGES[lang][intent])
