(() => {
  const header = document.getElementById('ckSiteHeader');
  if (!header || header.dataset.ready === '1') return;
  header.dataset.ready = '1';
  const nav = header.querySelector('.ck-site-nav');
  const toggle = document.getElementById('menuToggle');
  toggle?.addEventListener('click', () => {
    const opened = nav.classList.toggle('is-open');
    nav.classList.toggle('open', opened);
    toggle.setAttribute('aria-expanded', String(opened));
  });
  nav.querySelectorAll('a').forEach(link => link.addEventListener('click', () => {
    nav.classList.remove('is-open', 'open');
    toggle?.setAttribute('aria-expanded', 'false');
    nav.querySelectorAll('a').forEach(a => a.classList.toggle('is-active', a === link));
  }));
  document.getElementById('ckSiteAdmin')?.addEventListener('click', () => {
    document.getElementById('openAdmin')?.click();
  });
  const language = document.getElementById('ckSiteLanguage');
  try { language.value = localStorage.getItem('chezKetchupLanguage') || 'fr'; } catch (_) {}
  language?.addEventListener('change', () => {
    try { localStorage.setItem('chezKetchupLanguage', language.value); } catch (_) {}
    document.documentElement.lang = language.value;
    document.dispatchEvent(new CustomEvent('chezKetchupLanguageChange', {detail:{language:language.value}}));
  });
})();
