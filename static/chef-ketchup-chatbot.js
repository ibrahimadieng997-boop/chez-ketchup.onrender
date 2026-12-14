(() => {
  const root = document.getElementById("ck-chat-root");
  if (!root || root.dataset.initialized === "1") return;
  root.dataset.initialized = "1";
  const asset = root.dataset.mascot || "/static/assets/chef-ketchup-robot.webp";
  const api = root.dataset.api || "/api/chatbot";
  root.innerHTML = `
    <button class="ck-launcher" type="button" aria-label="Ouvrir Chef Ketchup AI">
      <img src="${asset}" alt="Chef Ketchup AI">
    </button>
    <section class="ck-panel" role="dialog" aria-label="Discussion avec Chef Ketchup AI" aria-modal="false">
      <header class="ck-header">
        <div class="ck-avatar-wrap"><img class="ck-avatar" src="${asset}" alt=""></div>
        <div><p class="ck-title">Chef Ketchup AI 👨‍🍳</p><div class="ck-subtitle">Assistant culinaire intelligent</div><div class="ck-online">● En ligne</div></div>
        <div class="ck-header-actions">
          <button class="ck-icon-btn ck-min" type="button" aria-label="Réduire">−</button>
          <button class="ck-icon-btn ck-close" type="button" aria-label="Fermer">×</button>
        </div>
      </header>
      <div class="ck-content">
        <div class="ck-welcome">
          <img src="${asset}" alt="Robot Chef Ketchup">
          <div class="ck-bubble"><strong>Bonjour ! 👋</strong><br>Je suis Chef Ketchup AI. Dites-moi, à quoi puis-je vous aider aujourd'hui ?</div>
        </div>
        <div class="ck-quick-grid">
          <button class="ck-quick" data-prompt="Présentez-moi votre menu."><span>🍴</span><span>Découvrir<br>la carte</span></button>
          <button class="ck-quick" data-prompt="Pouvez-vous me recommander un plat ?"><span>♨</span><span>Recommandation<br>de plat</span></button>
          <button class="ck-quick" data-prompt="Comment passer une commande ?"><span>🛒</span><span>Passer<br>une commande</span></button>
          <button class="ck-quick" data-prompt="Comment réserver une table ?"><span>▦</span><span>Réserver<br>une table</span></button>
          <button class="ck-quick" data-prompt="Quelle est votre adresse et quels sont vos horaires ?"><span>ⓘ</span><span>Horaires<br>et adresse</span></button>
          <button class="ck-quick" data-prompt="J'ai une autre question."><span>？</span><span>Autres<br>questions</span></button>
        </div>
        <div class="ck-messages" aria-live="polite"></div>
      </div>
      <form class="ck-form">
        <select class="ck-lang" aria-label="Langue">
          <option value="français">🇫🇷 FR</option>
          <option value="wolof">🇸🇳 WO</option>
          <option value="anglais">🇬🇧 EN</option>
        </select>
        <input type="text" maxlength="2000" placeholder="Écrivez votre message..." aria-label="Votre message">
        <button class="ck-send" type="submit" aria-label="Envoyer">➤</button>
      </form>
    </section>`;
  const panel = root.querySelector(".ck-panel");
  const launcher = root.querySelector(".ck-launcher");
  const input = root.querySelector("input");
  const messages = root.querySelector(".ck-messages");
  const language = root.querySelector(".ck-lang");
  const content = root.querySelector(".ck-content");

  function open() { panel.classList.add("is-open"); launcher.hidden = true; input.focus(); }
  function close() { panel.classList.remove("is-open"); launcher.hidden = false; }
  launcher.addEventListener("click", open);
  root.querySelector(".ck-close").addEventListener("click", close);
  root.querySelector(".ck-min").addEventListener("click", close);

  function addMessage(text, who) {
    const el = document.createElement("div");
    el.className = `ck-message ${who}`;
    el.textContent = text;
    messages.appendChild(el);
    content.scrollTop = content.scrollHeight;
    return el;
  }
  async function send(text) {
    const message = (text || "").trim();
    if (!message) return;
    addMessage(message, "user");
    input.value = "";
    const typing = document.createElement("div");
    typing.className = "ck-typing";
    typing.textContent = "Chef Ketchup AI prépare une réponse…";
    messages.appendChild(typing);
    content.scrollTop = content.scrollHeight;
    try {
      const response = await fetch(api, {
        method: "POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({message, language: language.value})
      });
      const data = await response.json();
      typing.remove();
      if (!response.ok) throw new Error(data.detail || "Service indisponible.");
      addMessage(data.reply || "Je n'ai pas reçu de réponse.", "bot");
    } catch (error) {
      typing.remove();
      addMessage(error.message || "Connexion impossible. Réessayez.", "bot");
    }
  }
  root.querySelector(".ck-form").addEventListener("submit", e => {
    e.preventDefault(); send(input.value);
  });
  root.querySelectorAll(".ck-quick").forEach(btn =>
    btn.addEventListener("click", () => send(btn.dataset.prompt))
  );
})();