(() => {
  const root = document.getElementById('ck-chat-root');
  if (!root || root.dataset.ready === '1') return;
  root.dataset.ready = '1';
  const mascot = root.dataset.mascot || '/static/assets/chef-ketchup-robot.webp';
  const endpoint = root.dataset.api || '/api/chatbot';
  root.innerHTML = `
    <button class="ck-chat-launcher" type="button" aria-label="Ouvrir Chef Ketchup AI"><img src="${mascot}" alt="Chef Ketchup AI"></button>
    <section class="ck-chat-panel" role="dialog" aria-label="Chef Ketchup AI">
      <header class="ck-chat-header"><img class="ck-chat-avatar" src="${mascot}" alt=""><div><div class="ck-chat-heading">Chef Ketchup AI 👨‍🍳</div><div class="ck-chat-subtitle">Assistant du restaurant · Réponses FAQ</div></div><button class="ck-chat-close" type="button" aria-label="Fermer">×</button></header>
      <div class="ck-chat-body"><div class="ck-chat-intro"><img src="${mascot}" alt="Robot Chef Ketchup"><p><strong>Bonjour !</strong><br>Je peux vous renseigner sur le menu, les commandes, les réservations, l'adresse et les paiements.</p></div>
      <div class="ck-chat-shortcuts"><button data-question="Présentez-moi votre menu">🍽️ Découvrir la carte</button><button data-question="Comment passer une commande ?">🛒 Commander</button><button data-question="Comment réserver une table ?">📅 Réserver</button><button data-question="Quelle est votre adresse ?">📍 Adresse</button><button data-question="Quels sont vos moyens de paiement ?">💳 Paiement</button><button data-question="Comment contacter le restaurant ?">☎ Contact</button></div><div class="ck-chat-messages" aria-live="polite"></div></div>
      <form class="ck-chat-form"><select aria-label="Langue"><option value="français">🇫🇷 FR</option><option value="wolof">🇸🇳 WO</option><option value="anglais">🇬🇧 EN</option></select><input maxlength="2000" placeholder="Écrivez votre message…" aria-label="Message"><button type="submit" aria-label="Envoyer">➤</button></form>
    </section>`;
  const panel = root.querySelector('.ck-chat-panel');
  const launcher = root.querySelector('.ck-chat-launcher');
  const input = root.querySelector('input');
  const messages = root.querySelector('.ck-chat-messages');
  const language = root.querySelector('select');
  const body = root.querySelector('.ck-chat-body');
  const open = () => { panel.classList.add('is-open'); launcher.hidden = true; input.focus(); };
  const close = () => { panel.classList.remove('is-open'); launcher.hidden = false; };
  launcher.addEventListener('click', open);
  root.querySelector('.ck-chat-close').addEventListener('click', close);
  document.addEventListener('chezKetchupLanguageChange', e => {
    const code = e.detail?.language;
    language.value = code === 'wo' ? 'wolof' : code === 'en' ? 'anglais' : 'français';
  });
  function addMessage(text, who) { const el = document.createElement('div'); el.className = `ck-chat-message ${who}`; el.textContent = text; messages.appendChild(el); body.scrollTop = body.scrollHeight; }
  async function send(value) {
    const message = (value || '').trim(); if (!message) return;
    addMessage(message, 'user'); input.value = '';
    const waiting = document.createElement('div'); waiting.className = 'ck-chat-message bot'; waiting.textContent = 'Chef Ketchup prépare une réponse…'; messages.appendChild(waiting);
    try {
      const response = await fetch(endpoint, {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message,language:language.value})});
      const data = await response.json(); if (!response.ok) throw new Error(data.detail || 'Service temporairement indisponible.');
      waiting.textContent = data.reply || 'Je ne dispose pas de réponse pour le moment.';
    } catch (error) { waiting.textContent = error.message || 'Connexion impossible. Réessayez.'; }
    body.scrollTop = body.scrollHeight;
  }
  root.querySelector('.ck-chat-form').addEventListener('submit', e => { e.preventDefault(); send(input.value); });
  root.querySelectorAll('[data-question]').forEach(button => button.addEventListener('click', () => send(button.dataset.question)));
})();
