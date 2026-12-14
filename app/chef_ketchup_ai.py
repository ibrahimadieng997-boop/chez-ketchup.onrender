"""
Chef Ketchup AI — moteur RAG multilingue.
Configuration via variables d'environnement :
OLLAMA_BASE_URL, OLLAMA_CHAT_MODEL, OLLAMA_EMBED_MODEL,
CHROMA_PATH, CHROMA_COLLECTION, NLLB_MODEL.
"""
import os
from functools import lru_cache
from typing import Optional

import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_chroma import Chroma

LANGUES = {
    "français": "fra_Latn",
    "anglais": "eng_Latn",
    "wolof": "wol_Latn",
}

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "gemma4:e4b")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "bge-m3")
CHROMA_PATH = os.getenv("CHROMA_PATH", "/content/chroma_db")
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "Restaurant_Chez_Ketchup")
NLLB_MODEL = os.getenv("NLLB_MODEL", "facebook/nllb-200-distilled-600M")

@lru_cache(maxsize=1)
def _get_translator():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(NLLB_MODEL)
    dtype = torch.float16 if device == "cuda" else torch.float32
    model = AutoModelForSeq2SeqLM.from_pretrained(
        NLLB_MODEL, torch_dtype=dtype
    ).to(device)
    model.eval()
    return tokenizer, model, device

def traduire(texte: str, langue_source: str, langue_cible: str) -> str:
    if not texte or langue_source == langue_cible:
        return texte
    tokenizer, model, device = _get_translator()
    tokenizer.src_lang = langue_source
    inputs = tokenizer(
        texte, return_tensors="pt", truncation=True, max_length=512
    ).to(device)
    target_id = tokenizer.convert_tokens_to_ids(langue_cible)
    with torch.inference_mode():
        output = model.generate(
            **inputs, forced_bos_token_id=target_id,
            max_new_tokens=256, num_beams=4
        )
    return tokenizer.batch_decode(output, skip_special_tokens=True)[0].strip()

@lru_cache(maxsize=1)
def _get_rag_components():
    if not os.path.isdir(CHROMA_PATH):
        raise RuntimeError(
            f"Base ChromaDB introuvable : {CHROMA_PATH}. "
            "Configure CHROMA_PATH vers le dossier contenant la base."
        )
    embeddings = OllamaEmbeddings(
        model=OLLAMA_EMBED_MODEL, base_url=OLLAMA_BASE_URL
    )
    vectorstore = Chroma(
        collection_name=CHROMA_COLLECTION,
        persist_directory=CHROMA_PATH,
        embedding_function=embeddings,
    )
    count = vectorstore._collection.count()
    if count == 0:
        raise RuntimeError(
            f"La collection ChromaDB '{CHROMA_COLLECTION}' est vide."
        )
    retriever = vectorstore.as_retriever(
        search_type="similarity", search_kwargs={"k": 4}
    )
    llm = ChatOllama(
        model=OLLAMA_CHAT_MODEL, base_url=OLLAMA_BASE_URL,
        temperature=0.2
    )
    return vectorstore, retriever, llm

def ask_ai(question: str, langue: str = "français") -> str:
    langue = (langue or "français").lower().strip()
    if langue not in LANGUES:
        raise ValueError("Langue non prise en charge : français, anglais ou wolof.")
    if not question or not question.strip():
        return "Bonjour ! Je suis Chef Ketchup AI. Comment puis-je vous aider ?"

    target_code = LANGUES[langue]
    question_fr = question.strip()
    if target_code != "fra_Latn":
        question_fr = traduire(question_fr, target_code, "fra_Latn")

    _, retriever, llm = _get_rag_components()
    docs = retriever.invoke(question_fr)
    contexte = "\n\n".join(
        d.page_content for d in docs if d.page_content and d.page_content.strip()
    )

    if not contexte:
        answer_fr = (
            "Je ne trouve pas cette information dans la documentation disponible. "
            "Vous pouvez contacter notre équipe au +221 78 146 90 90."
        )
    else:
        prompt = f"""
Tu es Chef Ketchup AI, l'assistant officiel du restaurant Chez Ketchup,
situé à Ouest Foire, Dakar, Sénégal. Tu es accueillant, concis et professionnel.

RÈGLES STRICTES :
- Réponds uniquement à partir du CONTEXTE.
- N'invente aucun plat, prix, ingrédient, disponibilité, horaire,
  frais ou délai de livraison.
- Les données marquées comme démonstration ne sont pas des tarifs officiels.
- Ne confirme jamais une commande, un paiement ou une réservation.
- Ne demande jamais de PIN, mot de passe ou code OTP.
- Si l'information manque, dis-le clairement et invite le client à contacter
  le restaurant au +221 78 146 90 90.
- Pour commander, invite le client à utiliser le menu et le panier de l'application.

CONTEXTE :
{contexte}

QUESTION :
{question_fr}

Réponds en français, simplement et chaleureusement.
"""
        result = llm.invoke(prompt)
        answer_fr = result.content.strip() if hasattr(result, "content") else str(result).strip()
        if not answer_fr:
            answer_fr = "Désolé, je n'ai pas pu préparer une réponse. Pouvez-vous reformuler ?"

    if target_code == "fra_Latn":
        return answer_fr
    try:
        return traduire(answer_fr, "fra_Latn", target_code) or answer_fr
    except Exception:
        return answer_fr

def chatbot_status():
    """Diagnostic léger, sans charger les modèles de traduction."""
    return {
        "collection": CHROMA_COLLECTION,
        "chroma_path": CHROMA_PATH,
        "ollama_url_configured": bool(OLLAMA_BASE_URL),
        "chat_model": OLLAMA_CHAT_MODEL,
        "embedding_model": OLLAMA_EMBED_MODEL,
    }
