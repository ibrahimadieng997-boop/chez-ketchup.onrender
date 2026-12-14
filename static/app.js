
/* =========================================================
   CHEZ KETCHUP - APPLICATION FRONTEND
   Catalogue, photos, défilement, panier, commandes,
   réservations, paiements et administration.
   ========================================================= */

const API = "";

let products = [];
let cart = [];
let activeCategory = "Tous";
let menuScrollTimer = null;

const $ = (selector) => document.querySelector(selector);

const money = (value) =>
    new Intl.NumberFormat("fr-FR").format(Number(value) || 0) + " FCFA";

const esc = (value) =>
    String(value ?? "").replace(/[&<>"']/g, (char) => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);

function imagePath(url) {
    const value = String(url || "").trim();
    return value || "/static/assets/food/plat-indisponible.webp";
}

/* =========================================================
   REQUÊTES API
   ========================================================= */

async function request(path, options = {}) {
    const response = await fetch(API + path, {
        ...options,
        headers: {
            ...(options.body ? {
                "Content-Type": "application/json"
            } : {}),
            ...(options.headers || {})
        }
    });

    const data = await response.json().catch(() => ({
        detail: `Réponse serveur invalide (HTTP ${response.status})`
    }));

    if (!response.ok) {
        throw new Error(
            data.detail || `Erreur HTTP ${response.status}`
        );
    }

    return data;
}

/* =========================================================
   CHARGEMENT DES PRODUITS
   ========================================================= */

async function loadProducts() {
    const grid = $("#foodGrid");
    const marquee = $("#dishMarqueeTrack");

    if (grid) {
        grid.innerHTML =
            '<p class="loading">Chargement de la carte…</p>';
    }

    if (marquee) {
        marquee.innerHTML =
            '<div class="dish-marquee-loading">Préparation de notre sélection…</div>';
    }

    try {
        const data = await request("/api/products");

        if (!Array.isArray(data)) {
            throw new Error(
                "Le serveur n'a pas retourné une liste de produits."
            );
        }

        products = data;

        renderProducts();
        renderDishMarquee();

        if (products.length === 0 && grid) {
            grid.innerHTML =
                '<p class="loading">Aucun plat disponible pour le moment.</p>';
        }

    } catch (error) {
        console.error(
            "Erreur de chargement des produits :",
            error
        );

        if (grid) {
            grid.innerHTML = `
                <div class="loading">
                    <strong>Impossible de charger la carte.</strong>
                    <p>${esc(error.message)}</p>
                    <button
                        type="button"
                        class="btn btn-gold"
                        id="retryProducts">
                        Réessayer
                    </button>
                </div>
            `;

            $("#retryProducts")?.addEventListener(
                "click",
                loadProducts
            );
        }

        if (marquee) {
            marquee.innerHTML = `
                <div class="dish-marquee-loading">
                    Les spécialités sont temporairement indisponibles.
                </div>
            `;
        }
    }
}

/* =========================================================
   AFFICHAGE DE LA CARTE
   ========================================================= */

function renderProducts() {
    const grid = $("#foodGrid");

    if (!grid) return;

    const shown = activeCategory === "Tous"
        ? products
        : products.filter(
            product => product.category === activeCategory
        );

    if (!shown.length) {
        grid.innerHTML =
            '<p class="loading">Aucun plat dans cette catégorie.</p>';
        return;
    }

    grid.innerHTML = shown.map(product => `
        <article class="food-card">

            <div class="food-image"
                 style="background-image:url('${esc(imagePath(product.image_url))}')">

                <img
                    src="${esc(imagePath(product.image_url))}"
                    alt="${esc(product.name)}"
                    loading="lazy"
                    onerror="this.onerror=null;this.src='/static/assets/food/plat-indisponible.webp';"
                >

                <span class="food-category">
                    ${esc(product.category)}
                </span>
            </div>

            <div class="food-info">

                <h3>${esc(product.name)}</h3>

                <p>${esc(product.description)}</p>

                <div class="food-bottom">

                    <span class="price">
                        ${money(product.price)}
                    </span>

                    <button
                        class="add-btn"
                        type="button"
                        data-add="${Number(product.id)}"
                        aria-label="Ajouter ${esc(product.name)}">
                        +
                    </button>

                </div>
            </div>
        </article>
    `).join("");

    grid.querySelectorAll("[data-add]").forEach(button => {
        button.addEventListener("click", () => {
            addToCart(Number(button.dataset.add));
        });
    });

    startMenuAutoScroll();
}

/* =========================================================
   DÉFILEMENT AUTOMATIQUE DE LA CARTE
   ========================================================= */

function startMenuAutoScroll() {
    const grid = $("#foodGrid");

    if (!grid) return;

    if (menuScrollTimer) {
        clearInterval(menuScrollTimer);
        menuScrollTimer = null;
    }

    let paused = false;

    grid.onmouseenter = () => {
        paused = true;
    };

    grid.onmouseleave = () => {
        paused = false;
    };

    grid.ontouchstart = () => {
        paused = true;
    };

    grid.ontouchend = () => {
        window.setTimeout(() => {
            paused = false;
        }, 1800);
    };

    menuScrollTimer = window.setInterval(() => {

        if (paused || activeCategory !== "Tous") {
            return;
        }

        const maxScroll =
            grid.scrollWidth - grid.clientWidth;

        if (maxScroll <= 8) return;

        if (grid.scrollLeft >= maxScroll - 2) {

            grid.scrollTo({
                left: 0,
                behavior: "smooth"
            });

        } else {

            grid.scrollLeft += 1;

        }

    }, 25);
}

/* =========================================================
   BANDEAU DES SPÉCIALITÉS
   ========================================================= */

function renderDishMarquee() {
    const track = $("#dishMarqueeTrack");

    if (!track) return;

    const featured = products.filter(product =>
        [
            "Plats sénégalais",
            "Dîner & grillades"
        ].includes(product.category)
    );

    if (!featured.length) {
        track.innerHTML =
            '<div class="dish-marquee-loading">Aucune spécialité disponible.</div>';
        return;
    }

    const createCards = () => featured.map(product => `
        <article class="dish-tile">

            <img
                src="${esc(imagePath(product.image_url))}"
                alt="${esc(product.name)}"
                loading="lazy"
                onerror="this.onerror=null;this.src='/static/assets/food/plat-indisponible.webp';"
            >

            <div class="dish-tile-info">

                <h3>${esc(product.name)}</h3>

                <div class="dish-tile-meta">

                    <span>${esc(product.category)}</span>

                    <strong>${money(product.price)}</strong>

                </div>
            </div>
        </article>
    `).join("");

    // Deux séquences identiques pour le défilement continu.
    track.innerHTML = `
        <div class="ck-marquee-sequence">
            ${createCards()}
        </div>

        <div class="ck-marquee-sequence" aria-hidden="true">
            ${createCards()}
        </div>
    `;

    track.style.display = "flex";
    track.style.width = "max-content";
    track.style.gap = "18px";
    track.style.animation =
        "ckDishMarquee 38s linear infinite";

    // CSS du défilement automatique.
    if (!document.getElementById("ckMarqueeStyle")) {

        const style = document.createElement("style");

        style.id = "ckMarqueeStyle";

        style.textContent = `
            .dish-marquee {
                overflow: hidden;
                width: 100%;
            }

            #dishMarqueeTrack:hover {
                animation-play-state: paused !important;
            }

            .ck-marquee-sequence {
                display: flex;
                flex: 0 0 auto;
                gap: 18px;
            }

            .dish-tile {
                flex: 0 0 270px;
                overflow: hidden;
            }

            .dish-tile img {
                display: block;
                width: 100%;
                height: 190px;
                object-fit: cover;
            }

            @keyframes ckDishMarquee {
                from {
                    transform: translateX(0);
                }

                to {
                    transform: translateX(-50%);
                }
            }

            @media (max-width: 600px) {
                .dish-tile {
                    flex-basis: 220px;
                }

                .dish-tile img {
                    height: 155px;
                }
            }
        `;

        document.head.appendChild(style);
    }
}

/* =========================================================
   PANIER
   ========================================================= */

function addToCart(id) {
    const product = products.find(
        item => Number(item.id) === id
    );

    if (!product) return;

    const line = cart.find(item => item.id === id);

    if (line) {
        line.quantity += 1;
    } else {
        cart.push({
            id: Number(product.id),
            name: product.name,
            price: Number(product.price),
            quantity: 1
        });
    }

    renderCart();
    toast("Plat ajouté au panier");
}

function changeQty(id, delta) {
    const line = cart.find(item => item.id === id);

    if (!line) return;

    line.quantity += delta;

    if (line.quantity <= 0) {
        cart = cart.filter(item => item.id !== id);
    }

    renderCart();
}

function total() {
    return cart.reduce(
        (sum, item) =>
            sum + item.price * item.quantity,
        0
    );
}

function renderCart() {

    const count = $("#cartCount");
    const cartTotal = $("#cartTotal");
    const modalTotal = $("#modalTotal");
    const checkoutItems = $("#checkoutOrderItems");
    const checkoutSummaryTotal = $("#checkoutSummaryTotal");
    const cartItems = $("#cartItems");

    if (count) {
        count.textContent = cart.reduce(
            (sum, item) => sum + item.quantity,
            0
        );
    }

    if (cartTotal) {
        cartTotal.textContent = money(total());
    }

    if (modalTotal) {
        modalTotal.textContent = money(total());
    }

    if (checkoutSummaryTotal) {
        checkoutSummaryTotal.textContent = money(total());
    }

    if (checkoutItems) {

        checkoutItems.innerHTML = cart.length
            ? cart.map(item => `
                <div class="checkout-item">

                    <span>
                        ${esc(item.name)} × ${item.quantity}
                    </span>

                    <b>
                        ${money(item.price * item.quantity)}
                    </b>

                </div>
            `).join("")
            : "<p>Aucun plat sélectionné.</p>";
    }

    if (cartItems) {

        cartItems.innerHTML = cart.length
            ? cart.map(item => `
                <div class="cart-line">

                    <div>
                        <b>${esc(item.name)}</b>
                        <small>
                            ${money(item.price)} × ${item.quantity}
                        </small>
                    </div>

                    <div class="qty">

                        <button
                            type="button"
                            data-minus="${item.id}">
                            −
                        </button>

                        <b>${item.quantity}</b>

                        <button
                            type="button"
                            data-plus="${item.id}">
                            +
                        </button>

                    </div>
                </div>
            `).join("")
            : `
                <p class="empty">
                    Votre panier est encore vide.<br>
                    Ajoutez un plat pour commencer.
                </p>
            `;

        cartItems.querySelectorAll("[data-minus]").forEach(button => {
            button.addEventListener("click", () => {
                changeQty(Number(button.dataset.minus), -1);
            });
        });

        cartItems.querySelectorAll("[data-plus]").forEach(button => {
            button.addEventListener("click", () => {
                changeQty(Number(button.dataset.plus), 1);
            });
        });
    }
}

/* =========================================================
   NOTIFICATIONS
   ========================================================= */

function toast(message) {
    const element = $("#toast");

    if (!element) return;

    element.textContent = message;
    element.classList.add("show");

    window.setTimeout(() => {
        element.classList.remove("show");
    }, 2400);
}

/* =========================================================
   FILTRES DES CATÉGORIES
   ========================================================= */

$("#filters")?.addEventListener("click", event => {

    const button = event.target.closest("[data-category]");

    if (!button) return;

    activeCategory = button.dataset.category;

    document.querySelectorAll(".filter").forEach(item => {
        item.classList.toggle("active", item === button);
    });

    renderProducts();
});

/* =========================================================
   PAIEMENTS
   ========================================================= */

function renderPaymentInstructions() {

    const method = $('[name="payment_method"]')?.value;
    const box = $("#paymentInstructions");

    if (!box) return;

    if (method === "wave") {

        box.innerHTML = `
            <strong>Wave — paiement par QR Code</strong>

            <p>
                Scannez le QR Code avec votre application Wave.
                Après paiement, conservez la preuve et la référence
                de commande. Le restaurant vérifiera le règlement
                avant de marquer la commande comme payée.
            </p>

            <img
                src="/static/assets/wave_qr.png"
                alt="QR Code Wave"
                onerror="this.style.display='none'"
            >
        `;

    } else if (method === "orange_money") {

        box.innerHTML = `
            <strong>Orange Money</strong>

            <p>
                Envoyez le montant au numéro 77 282 92 34.
                Conservez le SMS de confirmation et communiquez
                la référence de commande au restaurant.
                Le paiement sera vérifié manuellement.
            </p>
        `;

    } else {

        box.innerHTML = `
            <strong>Espèces</strong>

            <p>
                Le règlement sera effectué au restaurant.
                La commande reste à confirmer par l’équipe.
            </p>
        `;
    }
}

$('[name="payment_method"]')?.addEventListener(
    "change",
    renderPaymentInstructions
);

/* =========================================================
   VALIDATION DE COMMANDE
   ========================================================= */

function closeModal() {

    const modal = $("#checkoutModal");

    if (!modal) return;

    modal.classList.remove("open");
    modal.setAttribute("aria-hidden", "true");
}

$("#checkoutBtn")?.addEventListener("click", () => {

    if (!cart.length) {
        toast("Ajoutez d’abord un plat à votre panier.");
        return;
    }

    const modal = $("#checkoutModal");

    if (!modal) return;

    modal.classList.add("open");
    modal.setAttribute("aria-hidden", "false");

    renderPaymentInstructions();
});

$("#closeModal")?.addEventListener("click", closeModal);

$("#checkoutModal")?.addEventListener("click", event => {

    if (event.target.id === "checkoutModal") {
        closeModal();
    }
});

$("#orderForm")?.addEventListener("submit", async event => {

    event.preventDefault();

    const form = new FormData(event.currentTarget);
    const table = form.get("table_number");

    const payload = {
        customer_name: form.get("customer_name"),
        phone: form.get("phone"),
        order_type: form.get("order_type"),
        table_number: table ? Number(table) : null,
        payment_method: form.get("payment_method"),
        notes: form.get("notes"),

        items: cart.map(item => ({
            product_id: item.id,
            quantity: item.quantity
        }))
    };

    const message = $("#orderMessage");

    if (message) {
        message.textContent = "Envoi en cours…";
    }

    try {

        const result = await request("/api/orders", {
            method: "POST",
            body: JSON.stringify(payload)
        });

        if (message) {
            message.textContent =
                `Commande #${result.id} enregistrée. Le restaurant doit la confirmer. Paiement : à vérifier.`;
        }

        cart = [];

        renderCart();

        event.currentTarget.reset();

        window.setTimeout(closeModal, 2600);

    } catch (error) {

        if (message) {
            message.textContent = error.message;
        }

    }
});

/* =========================================================
   RÉSERVATIONS
   ========================================================= */

$("#reservationForm")?.addEventListener("submit", async event => {

    event.preventDefault();

    const formElement = event.currentTarget;
    const form = new FormData(formElement);

    const payload = Object.fromEntries(form.entries());

    payload.guests = Number(payload.guests);

    const message = $("#reservationMessage");

    if (message) {
        message.textContent = "Envoi…";
    }

    try {

        const result = await request("/api/reservations", {
            method: "POST",
            body: JSON.stringify(payload)
        });

        if (message) {
            message.textContent = result.message;
        }

        formElement.reset();

    } catch (error) {

        if (message) {
            message.textContent = error.message;
        }

    }
});

/* =========================================================
   NAVIGATION RESPONSIVE
   Compatibilité anciens et nouveaux identifiants
   ========================================================= */

const menuButton =
    $("#ckMenuToggle") || $("#menuToggle");

const mainNavigation =
    $("#ckMainNav") || $("#mainNav");

menuButton?.addEventListener("click", () => {

    if (!mainNavigation) return;

    const isOpen = mainNavigation.classList.contains("is-open")
        || mainNavigation.classList.contains("open");

    mainNavigation.classList.toggle("is-open", !isOpen);
    mainNavigation.classList.toggle("open", !isOpen);

    menuButton.setAttribute(
        "aria-expanded",
        String(!isOpen)
    );
});

mainNavigation?.querySelectorAll("a").forEach(link => {

    link.addEventListener("click", () => {

        mainNavigation.classList.remove("is-open", "open");

        menuButton?.setAttribute("aria-expanded", "false");

    });

});

/* =========================================================
   DÉFILEMENT HORIZONTAL DE LA CARTE
   ========================================================= */

const foodRail = $("#foodGrid");

$("#menuPrev")?.addEventListener("click", () => {

    foodRail?.scrollBy({
        left: -Math.max(280, foodRail.clientWidth * 0.82),
        behavior: "smooth"
    });

});

$("#menuNext")?.addEventListener("click", () => {

    foodRail?.scrollBy({
        left: Math.max(280, foodRail.clientWidth * 0.82),
        behavior: "smooth"
    });

});

foodRail?.addEventListener("wheel", event => {

    if (Math.abs(event.deltaY) > Math.abs(event.deltaX)) {

        event.preventDefault();

        foodRail.scrollBy({
            left: event.deltaY,
            behavior: "auto"
        });

    }

}, { passive: false });

/* =========================================================
   ADMINISTRATION
   ========================================================= */

const adminOverlay = $("#adminOverlay");

$("#openAdmin")?.addEventListener("click", () => {

    if (!adminOverlay) return;

    adminOverlay.classList.add("open");

    adminOverlay.setAttribute("aria-hidden", "false");

    document.body.style.overflow = "hidden";

});

$("#closeAdmin")?.addEventListener("click", () => {

    if (!adminOverlay) return;

    adminOverlay.classList.remove("open");

    adminOverlay.setAttribute("aria-hidden", "true");

    document.body.style.overflow = "";

});

/* =========================================================
   INITIALISATION
   ========================================================= */

const year = $("#year");

if (year) {
    year.textContent = new Date().getFullYear();
}

const params = new URLSearchParams(window.location.search);

const tableNumber = params.get("table");

if (tableNumber) {

    const tableField = $('[name="table_number"]');
    const orderType = $('[name="order_type"]');

    if (tableField) {
        tableField.value = tableNumber;
    }

    if (orderType) {
        orderType.value = "sur_place";
    }
}

// Initialiser le panier puis charger les produits.
renderCart();
loadProducts();

console.log("Chez Ketchup : application frontend initialisée.");
