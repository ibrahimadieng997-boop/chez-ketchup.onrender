document.addEventListener("DOMContentLoaded", () => {
    const root = document.getElementById("ck-chat-root");
    if (!root) {
        console.warn("Chef Ketchup AI : conteneur #ck-chat-root introuvable.");
        return;
    }

    const apiUrl = root.dataset.api || "/api/chatbot";
    const mascot = root.dataset.mascot || "/static/assets/chef-ketchup-robot.svg";

    root.innerHTML = `
        <button class="ck-chat-launcher" id="ckChatLauncher" aria-label="Ouvrir Chef Ketchup AI">
            <img src="${mascot}" alt="Chef Ketchup AI">
        </button>
        <section class="ck-chat-panel" id="ckChatPanel" aria-label="Assistant Chez Ketchup">
            <header class="ck-chat-header">
                <img src="${mascot}" alt="Assistant">
                <div><strong>Chef Ketchup AI</strong><small>Votre assistant restaurant</small></div>
                <button class="ck-chat-close" id="ckChatClose" aria-label="Fermer">×</button>
            </header>
            <div class="ck-chat-messages" id="ckChatMessages" aria-live="polite">
                <div class="ck-chat-message bot">Bonjour ! Bienvenue chez Ketchup. Comment puis-je vous aider ?</div>
            </div>
            <select class="ck-chat-language" id="ckChatLanguage" aria-label="Langue du chatbot">
                <option value="fr">🇫🇷 Français</option><option value="en">🇬🇧 English</option><option value="wo">🇸🇳 Wolof</option>
            </select>
            <form class="ck-chat-form" id="ckChatForm">
                <input id="ckChatInput" type="text" placeholder="Écrivez votre message..." autocomplete="off" required>
                <button type="submit" aria-label="Envoyer">➤</button>
            </form>
        </section>`;

    const launcher = document.getElementById("ckChatLauncher");
    const panel = document.getElementById("ckChatPanel");
    const close = document.getElementById("ckChatClose");
    const form = document.getElementById("ckChatForm");
    const input = document.getElementById("ckChatInput");
    const messages = document.getElementById("ckChatMessages");
    const language = document.getElementById("ckChatLanguage");
    const siteLanguage = document.getElementById("ckSiteLanguage");

    language.value = localStorage.getItem("ck-language") || "fr";
    if (siteLanguage) siteLanguage.addEventListener("change", () => language.value = siteLanguage.value);
    document.addEventListener("chezKetchupLanguageChange", event => language.value = event.detail.language);
    language.addEventListener("change", () => {
        localStorage.setItem("ck-language", language.value);
        if (siteLanguage) siteLanguage.value = language.value;
        document.documentElement.lang = language.value;
    });
    launcher.addEventListener("click", () => panel.classList.toggle("is-open"));
    close.addEventListener("click", () => panel.classList.remove("is-open"));

    function addMessage(message, type) {
        const element = document.createElement("div");
        element.className = `ck-chat-message ${type}`;
        element.textContent = message;
        messages.appendChild(element);
        messages.scrollTop = messages.scrollHeight;
    }

    form.addEventListener("submit", async event => {
        event.preventDefault();
        const message = input.value.trim();
        if (!message) return;
        addMessage(message, "user");
        input.value = "";
        input.disabled = true;
        try {
            const response = await fetch(apiUrl, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message, language: language.value })
            });
            if (!response.ok) throw new Error(`Erreur HTTP ${response.status}`);
            const data = await response.json();
            addMessage(data.answer || "Je n'ai pas pu trouver une réponse.", "bot");
        } catch (error) {
            console.error("Erreur chatbot :", error);
            addMessage("Désolé, une erreur est survenue. Réessayez dans un instant.", "bot");
        } finally {
            input.disabled = false;
            input.focus();
        }
    });
});
