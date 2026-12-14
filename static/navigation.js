document.addEventListener("DOMContentLoaded", () => {
    const menuButton = document.getElementById("ckMenuToggle");
    const navigation = document.getElementById("ckMainNav");
    const languageSelect = document.getElementById("ckSiteLanguage");

    if (menuButton && navigation) {
        menuButton.addEventListener("click", () => {
            const isOpen = navigation.classList.toggle("is-open");
            menuButton.setAttribute("aria-expanded", String(isOpen));
            menuButton.textContent = isOpen ? "✕" : "☰";
        });
        navigation.querySelectorAll("a").forEach(link => {
            link.addEventListener("click", () => {
                navigation.classList.remove("is-open");
                menuButton.setAttribute("aria-expanded", "false");
                menuButton.textContent = "☰";
            });
        });
    }

    if (languageSelect) {
        const savedLanguage = localStorage.getItem("ck-language") || "fr";
        languageSelect.value = savedLanguage;
        document.documentElement.lang = savedLanguage;
        languageSelect.addEventListener("change", () => {
            const language = languageSelect.value;
            localStorage.setItem("ck-language", language);
            document.documentElement.lang = language;
            document.dispatchEvent(new CustomEvent("chezKetchupLanguageChange", {
                detail: { language }
            }));
        });
    }

    const year = document.getElementById("year");
    if (year) year.textContent = new Date().getFullYear();
});
