/* ==========================================================
   CHEZ KETCHUP — NAVIGATION ET SÉLECTEUR DE LANGUE
   Fichier : /static/navigation.js
   ========================================================== */

(() => {
  "use strict";

  const initNavigation = () => {
    const root = document.getElementById("ckHeader");
    if (!root || root.dataset.initialized === "true") return;
    root.dataset.initialized = "true";

    const toggle = root.querySelector("#ckLanguageToggle");
    const dropdown = root.querySelector("#ckLanguageDropdown");
    const flag = root.querySelector("#ckSelectedFlag");
    const label = root.querySelector("#ckSelectedLanguage");

    const languages = {
      fr: { flag: "🇫🇷", label: "Français" },
      en: { flag: "🇬🇧", label: "English" },
      wo: { flag: "🇸🇳", label: "Wolof" }
    };

    const closeDropdown = () => {
      dropdown.hidden = true;
      toggle.setAttribute("aria-expanded", "false");
    };

    const openDropdown = () => {
      dropdown.hidden = false;
      toggle.setAttribute("aria-expanded", "true");
    };

    const applySelectedLanguage = (code, notify = true) => {
      const selected = languages[code] ? code : "fr";
      const option = languages[selected];

      flag.textContent = option.flag;
      label.textContent = option.label;

      dropdown.querySelectorAll("[data-lang]").forEach((button) => {
        button.setAttribute(
          "aria-selected",
          String(button.dataset.lang === selected)
        );
      });

      try {
        localStorage.setItem("chezKetchupLanguage", selected);
      } catch (error) {
        console.warn("Impossible de mémoriser la langue :", error);
      }

      document.documentElement.lang = selected === "wo" ? "wo" : selected;

      if (notify) {
        // Événement à écouter dans le système de traduction du site
        // et dans le chatbot Chef Ketchup AI.
        document.dispatchEvent(
          new CustomEvent("chezKetchupLanguageChange", {
            detail: { language: selected }
          })
        );

        // Compatibilité avec une fonction de traduction déjà présente.
        if (typeof window.applyLanguage === "function") {
          window.applyLanguage(selected);
        }
      }
    };

    toggle.addEventListener("click", () => {
      if (dropdown.hidden) openDropdown();
      else closeDropdown();
    });

    dropdown.querySelectorAll("button[data-lang]").forEach((button) => {
      button.addEventListener("click", () => {
        applySelectedLanguage(button.dataset.lang);
        closeDropdown();
      });
    });

    document.addEventListener("click", (event) => {
      if (!root.querySelector("#ckLanguage").contains(event.target)) {
        closeDropdown();
      }
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        closeDropdown();
        toggle.focus();
      }
    });

    // Mettre en évidence la rubrique correspondant au hash de l'URL.
    const updateActiveLink = () => {
      const current = (window.location.hash || "#accueil").slice(1);
      root.querySelectorAll(".ck-nav-link").forEach((link) => {
        const active = link.dataset.nav === current;
        link.classList.toggle("is-active", active);
        if (active) link.setAttribute("aria-current", "page");
        else link.removeAttribute("aria-current");
      });
    };

    root.querySelectorAll(".ck-nav-link").forEach((link) => {
      link.addEventListener("click", () => {
        root.querySelectorAll(".ck-nav-link").forEach((item) => {
          item.classList.remove("is-active");
          item.removeAttribute("aria-current");
        });
        link.classList.add("is-active");
        link.setAttribute("aria-current", "page");
      });
    });

    window.addEventListener("hashchange", updateActiveLink);
    updateActiveLink();

    let saved = "fr";
    try {
      saved = localStorage.getItem("chezKetchupLanguage") || "fr";
    } catch (error) {
      console.warn("Lecture de la langue mémorisée impossible :", error);
    }

    applySelectedLanguage(saved, false);
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initNavigation, { once: true });
  } else {
    initNavigation();
  }
})();
