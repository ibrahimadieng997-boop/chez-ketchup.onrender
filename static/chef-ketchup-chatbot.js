/* static/chef-ketchup-chatbot.js — Chef Ketchup AI */
document.addEventListener("DOMContentLoaded", () => {
  "use strict";
  const root = document.getElementById("ck-chat-root");
  if (!root || root.dataset.initialized === "true") return;
  root.dataset.initialized = "true";

  const apiUrl = root.dataset.api || "/api/chatbot";
  const mascot = root.dataset.mascot || "/static/assets/chef-ketchup-robot.webp";
  const text = {
    fr: {
      subtitle:"Votre assistant culinaire intelligent", welcome:"Salam ! Bienvenue chez Chez Ketchup 👋\n\nJe suis Chef Ketchup AI, votre agent intelligent. Je peux vous présenter notre menu, vous conseiller selon votre budget et vous aider à commander.\n\nQu’est-ce qui vous ferait plaisir aujourd’hui ?",
      menu:"Voir le menu", budget:"Choisir selon mon budget", order:"Commander",
      placeholder:"Posez votre question ici...", typing:"Chef Ketchup AI prépare une réponse...",
      error:"Désolé, une erreur est survenue. Réessayez dans un instant.", foot:"Réponse intelligente • Français • Wolof • English"
    },
    en: {
      subtitle:"Your intelligent dining assistant", welcome:"Hello! Welcome to Chez Ketchup 👋\n\nI'm Chef Ketchup AI, your intelligent agent. I can show you our menu, recommend dishes for your budget and help you place an order.\n\nWhat would you like today?",
      menu:"View the menu", budget:"Find dishes for my budget", order:"Place an order",
      placeholder:"Ask your question here...", typing:"Chef Ketchup AI is preparing an answer...",
      error:"Sorry, something went wrong. Please try again.", foot:"Smart replies • French • Wolof • English"
    },
    wo: {
      subtitle:"Sa jàppalekat bu xereñ ci lekk", welcome:"Salam! Dalal ak jàmm ci Chez Ketchup 👋\n\nMaa ngi tudd Chef Ketchup AI. Mën naa la won sunu menu, dimbali la ci sa xaalis, te jàppale la ci defar sa commande.\n\nLan nga bëgg lekk tey?",
      menu:"Xool menu bi", budget:"Tànn ci sa xaalis", order:"Defar commande",
      placeholder:"Bindal sa laaj fii...", typing:"Chef Ketchup AI mi ngi tontu...",
      error:"Jéggalu, am na njuumte. Jéemaatal.", foot:"Tontu bu xereñ • Français • Wolof • English"
    }
  };

  root.innerHTML = `
    <button class="ck-chat-launcher" id="ckChatLauncher" type="button" aria-label="Ouvrir Chef Ketchup AI">
      <img src="${mascot}" alt="Mascotte Chef Ketchup AI">
      <span class="ck-launcher-copy"><strong>CHEF KETCHUP AI</strong><small><i></i> AGENT IA • EN LIGNE</small></span>
      <span class="ck-launcher-icon" aria-hidden="true">▤</span>
    </button>
    <section class="ck-chat-panel" id="ckChatPanel" role="dialog" aria-label="Assistant Chef Ketchup AI" aria-modal="false">
      <header class="ck-chat-header">
        <img src="${mascot}" alt="Robot Chef Ketchup">
        <div class="ck-chat-heading">
          <strong>CHEF KETCHUP AI</strong>
          <small id="ckChatSubtitle">Votre assistant culinaire intelligent</small>
          <span class="ck-chat-status"><i></i> AGENT IA EN LIGNE</span>
        </div>
        <div class="ck-chat-tools">
          <button class="ck-chat-tool" id="ckChatMinimize" type="button" aria-label="Réduire">−</button>
          <button class="ck-chat-close" id="ckChatClose" type="button" aria-label="Fermer">×</button>
        </div>
      </header>
      <div class="ck-chat-languages" role="group" aria-label="Choisir la langue">
        <button class="ck-chat-lang active" data-lang="fr" type="button">🇫🇷 FR</button>
        <button class="ck-chat-lang" data-lang="wo" type="button">🇸🇳 WO</button>
        <button class="ck-chat-lang" data-lang="en" type="button">🇬🇧 EN</button>
      </div>
      <div class="ck-chat-messages" id="ckChatMessages" aria-live="polite">
        <div class="ck-chat-welcome"><img class="ck-chat-avatar" src="${mascot}" alt=""><div class="ck-chat-message bot" id="ckChatWelcome"></div></div>
      </div>
      <div class="ck-chat-quick" id="ckChatQuick">
        <button type="button" data-prompt="Présente-moi le menu complet avec les prix."><span>☷</span><b id="ckQuickMenu">Voir le menu</b></button>
        <button type="button" data-prompt="J'ai un budget de 3000 FCFA. Quels plats peux-tu me proposer ?"><span>◉</span><b id="ckQuickBudget">Choisir selon mon budget</b></button>
        <button type="button" data-prompt="Je souhaite passer une commande. Guide-moi."><span>🛒</span><b id="ckQuickOrder">Commander</b></button>
      </div>
      <div class="ck-chat-footnote" id="ckChatFootnote"></div>
      <form class="ck-chat-form" id="ckChatForm">
        <input id="ckChatInput" type="text" maxlength="1000" autocomplete="off" placeholder="Posez votre question ici..." required>
        <button class="ck-chat-send" type="submit" aria-label="Envoyer">➤</button>
      </form>
    </section>`;

  const panel = document.getElementById("ckChatPanel");
  const messages = document.getElementById("ckChatMessages");
  const input = document.getElementById("ckChatInput");
  const form = document.getElementById("ckChatForm");
  const launcher = document.getElementById("ckChatLauncher");
  let language = "fr";
  let firstOpen = true;

  try {
    const saved = localStorage.getItem("ck-language") || localStorage.getItem("chezKetchupLanguage");
    if (["fr","wo","en"].includes(saved)) language = saved;
  } catch (_) {}

  function applyLanguage(code) {
    language = ["fr","wo","en"].includes(code) ? code : "fr";
    const t = text[language];
    document.querySelectorAll(".ck-chat-lang").forEach(b => b.classList.toggle("active", b.dataset.lang === language));
    document.getElementById("ckChatSubtitle").textContent = t.subtitle;
    document.getElementById("ckChatWelcome").textContent = t.welcome;
    document.getElementById("ckQuickMenu").textContent = t.menu;
    document.getElementById("ckQuickBudget").textContent = t.budget;
    document.getElementById("ckQuickOrder").textContent = t.order;
    document.getElementById("ckChatFootnote").textContent = t.foot;
    input.placeholder = t.placeholder;
    document.documentElement.lang = language;
    try { localStorage.setItem("ck-language", language); localStorage.setItem("chezKetchupLanguage", language); } catch (_) {}
    const siteLanguage = document.getElementById("ckSiteLanguage");
    if (siteLanguage) siteLanguage.value = language;
  }

  function openPanel() {
    panel.classList.remove("is-minimized");
    panel.classList.add("is-open");
    launcher.setAttribute("aria-expanded", "true");
    if (!firstOpen) input.focus();
    firstOpen = false;
  }
  function closePanel() {
    panel.classList.remove("is-open");
    launcher.setAttribute("aria-expanded", "false");
  }
  function addMessage(content, type) {
    const el = document.createElement("div");
    el.className = `ck-chat-message ${type}`;
    el.textContent = content;
    messages.appendChild(el);
    messages.scrollTop = messages.scrollHeight;
    return el;
  }
  async function ask(message) {
    if (!message.trim()) return;
    openPanel();
    panel.classList.add("has-conversation");
    document.getElementById("ckChatQuick").classList.add("is-hidden");
    addMessage(message, "user");
    input.value = "";
    input.disabled = true;
    const send = form.querySelector("button");
    send.disabled = true;
    const typing = addMessage(text[language].typing, "typing");
    try {
      const response = await fetch(apiUrl, {
        method:"POST", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({message, language})
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      typing.className = "ck-chat-message bot";
      typing.textContent = data.answer || "Je n'ai pas trouvé de réponse.";
    } catch (err) {
      console.error("Chef Ketchup AI:", err);
      typing.className = "ck-chat-message bot";
      typing.textContent = text[language].error;
    } finally {
      input.disabled = false;
      send.disabled = false;
      input.focus();
      messages.scrollTop = messages.scrollHeight;
    }
  }

  launcher.addEventListener("click", () => panel.classList.contains("is-open") ? closePanel() : openPanel());
  document.getElementById("ckChatClose").addEventListener("click", closePanel);
  document.getElementById("ckChatMinimize").addEventListener("click", () => panel.classList.toggle("is-minimized"));
  document.querySelectorAll(".ck-chat-lang").forEach(b => b.addEventListener("click", () => applyLanguage(b.dataset.lang)));
  document.getElementById("ckChatQuick").addEventListener("click", e => {
    const button = e.target.closest("button[data-prompt]");
    if (button) ask(button.dataset.prompt);
  });
  form.addEventListener("submit", e => { e.preventDefault(); ask(input.value.trim()); });
  document.addEventListener("chezKetchupLanguageChange", e => {
    if (e.detail?.language) applyLanguage(e.detail.language);
  });
  const siteLanguage = document.getElementById("ckSiteLanguage");
  if (siteLanguage) siteLanguage.addEventListener("change", () => applyLanguage(siteLanguage.value));

  applyLanguage(language);
  messages.scrollTop = 0;
  // Ouverture automatique à la première visite ; préférence mémorisée ensuite.
  let hasSeen = false;
  try { hasSeen = localStorage.getItem("ck-chat-welcomed") === "1"; } catch (_) {}
  if (!hasSeen) {
    window.setTimeout(() => {
      openPanel();
      try { localStorage.setItem("ck-chat-welcomed", "1"); } catch (_) {}
    }, 900);
  }
  document.addEventListener("keydown", e => { if (e.key === "Escape") closePanel(); });
});
