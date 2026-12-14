# import os
# import io
# import json
# import hmac
# import hashlib
# import urllib.request
# import urllib.error
# from pathlib import Path
# from urllib.parse import quote

# import qrcode
# from fastapi import FastAPI, Depends, HTTPException
# from fastapi.responses import StreamingResponse, FileResponse
# from fastapi.staticfiles import StaticFiles
# from fastapi.middleware.cors import CORSMiddleware
# from sqlalchemy.orm import Session
# from sqlalchemy import select, func
# from dotenv import load_dotenv
# from reportlab.lib.pagesizes import A4
# from reportlab.pdfgen import canvas

# from .database import Base, engine, get_db
# from .models import Product, Order, OrderItem, Reservation, RestaurantTable
# from .schemas import (
#     ProductCreate,
#     OrderCreate,
#     ReservationCreate,
#     StatusUpdate,
#     PaymentStatusUpdate,
# )
# from .security import create_token, require_admin
# from .chatbot_routes import router as chatbot_router


# # ============================================================
# # CONFIGURATION
# # ============================================================

# load_dotenv()

# ROOT = Path(__file__).resolve().parent.parent
# STATIC_DIR = ROOT / "static"

# Base.metadata.create_all(bind=engine)

# app = FastAPI(
#     title="Chez Ketchup API",
#     version="1.0.0",
#     description="API du menu QR et des commandes Chez Ketchup",
# )

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=False,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# app.mount(
#     "/static",
#     StaticFiles(directory=STATIC_DIR),
#     name="static",
# )

# # Active le chatbot FAQ sur /api/chatbot.
# app.include_router(chatbot_router)


# # ============================================================
# # PAGES WEB
# # ============================================================

# @app.get("/", include_in_schema=False)
# def home():
#     return FileResponse(STATIC_DIR / "index.html")


# @app.get("/admin", include_in_schema=False)
# def admin_page():
#     return FileResponse(STATIC_DIR / "admin.html")


# # ============================================================
# # INITIALISATION DU MENU ET DES TABLES
# # ============================================================

# @app.on_event("startup")
# def seed_data():
#     from .database import SessionLocal

#     db = SessionLocal()

#     try:
#         menu_items = [
#             (
#                 "Thiébou Dieune",
#                 "Riz au poisson, légumes et sauce tomate.",
#                 "Plats sénégalais",
#                 4500,
#                 "/static/assets/food/thiebou-dieune.webp",
#             ),
#             (
#                 "Domoda",
#                 "Plat mijoté en sauce tomate, servi avec du riz.",
#                 "Plats sénégalais",
#                 4000,
#                 "/static/assets/food/domoda.webp",
#             ),
#             (
#                 "Thiébou Guinar",
#                 "Riz accompagné de poulet et de légumes.",
#                 "Plats sénégalais",
#                 4500,
#                 "/static/assets/food/thiebou-guinar.webp",
#             ),
#             (
#                 "Soupou Kandia",
#                 "Sauce au gombo et poisson, accompagnée de riz.",
#                 "Plats sénégalais",
#                 5000,
#                 "/static/assets/food/soupou-kandia.webp",
#             ),
#             (
#                 "Yassa Dieune",
#                 "Poisson et sauce aux oignons, citron et moutarde.",
#                 "Plats sénégalais",
#                 4500,
#                 "/static/assets/food/yassa-dieune.webp",
#             ),
#             (
#                 "Thiébou Diaga",
#                 "Riz au poisson avec une garniture généreuse.",
#                 "Plats sénégalais",
#                 5500,
#                 "/static/assets/food/thiebou-diaga.webp",
#             ),
#             (
#                 "Steak de bœuf et frites",
#                 "Pièces de bœuf accompagnées de frites et de crudités.",
#                 "Dîner & grillades",
#                 5000,
#                 "/static/assets/food/steak-frites.webp",
#             ),
#             (
#                 "Mafé poisson",
#                 "Poisson servi avec une sauce onctueuse à l’arachide et du riz.",
#                 "Plats sénégalais",
#                 5000,
#                 "/static/assets/food/mafe-poisson.webp",
#             ),
#             (
#                 "Yassa poisson — plateau",
#                 "Poisson accompagné de riz, d’oignons citronnés et de garnitures.",
#                 "Plats sénégalais",
#                 6000,
#                 "/static/assets/food/yassa-poisson-plateau.webp",
#             ),
#             (
#                 "Petit plat maison",
#                 "Assortiment du jour avec riz, poisson et accompagnements selon disponibilité.",
#                 "Plats sénégalais",
#                 3500,
#                 "/static/assets/food/petit-plat.webp",
#             ),
#             (
#                 "Caldou maison",
#                 "Poisson servi avec une sauce citronnée et des légumes.",
#                 "Plats sénégalais",
#                 5000,
#                 "/static/assets/food/caldou-maison.webp",
#             ),
#             (
#                 "Poisson braisé — plateau",
#                 "Poisson grillé, riz et accompagnements maison.",
#                 "Dîner & grillades",
#                 6500,
#                 "/static/assets/food/poisson-braise-plateau.webp",
#             ),
#             (
#                 "Filet de poisson grillé",
#                 "Filet de poisson grillé, citron et accompagnement.",
#                 "Dîner & grillades",
#                 5500,
#                 "/static/assets/food/filet-poisson-grille.webp",
#             ),
#             (
#                 "Riz et sauce maison",
#                 "Riz accompagné d’une sauce mijotée et de garnitures.",
#                 "Plats sénégalais",
#                 4000,
#                 "/static/assets/food/riz-sauce-maison.webp",
#             ),
#             (
#                 "Mafé viande",
#                 "Sauce à l'arachide, viande et légumes, avec riz.",
#                 "Plats sénégalais",
#                 4500,
#                 "https://images.unsplash.com/photo-1547592180-85f173990554?w=900",
#             ),
#             (
#                 "Yassa Poulet",
#                 "Poulet mariné au citron et aux oignons, servi avec du riz.",
#                 "Plats sénégalais",
#                 4500,
#                 "https://images.unsplash.com/photo-1532550907401-a500c9a57435?w=900",
#             ),
#             (
#                 "Caldou",
#                 "Poisson mijoté dans une sauce légère aux légumes et citron.",
#                 "Plats sénégalais",
#                 5000,
#                 "https://images.unsplash.com/photo-1519708227418-c8fd9a32b7a2?w=900",
#             ),
#             (
#                 "Thiou Curry",
#                 "Viande ou poulet mijoté dans une sauce tomate aux légumes.",
#                 "Plats sénégalais",
#                 4500,
#                 "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=900",
#             ),
#             (
#                 "Riz au poisson blanc",
#                 "Riz parfumé accompagné de poisson et de légumes.",
#                 "Plats sénégalais",
#                 4500,
#                 "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=900",
#             ),
#             (
#                 "Ndambe",
#                 "Haricots mijotés à la tomate, traditionnellement servis avec du pain.",
#                 "Plats sénégalais",
#                 1500,
#                 "/static/assets/food/ndambe-maison.webp",
#             ),
#             (
#                 "Fondé",
#                 "Préparation traditionnelle à base de mil, selon la recette maison.",
#                 "Plats sénégalais",
#                 2000,
#                 "https://images.unsplash.com/photo-1490645935967-10de6ba17061?w=900",
#             ),
#             (
#                 "Lakh",
#                 "Bouillie de mil servie avec une préparation lactée sucrée.",
#                 "Plats sénégalais",
#                 2000,
#                 "/static/assets/food/lakh-maison.webp",
#             ),
#             (
#                 "Dibi Mouton",
#                 "Mouton grillé, oignons et moutarde, avec accompagnement.",
#                 "Dîner & grillades",
#                 6000,
#                 "https://images.unsplash.com/photo-1544025162-d76694265947?w=900",
#             ),
#             (
#                 "Dibi Poulet",
#                 "Poulet grillé et assaisonné, servi avec oignons.",
#                 "Dîner & grillades",
#                 5000,
#                 "https://images.unsplash.com/photo-1598103442097-8b74394b95c6?w=900",
#             ),
#             (
#                 "Poulet Braisé",
#                 "Poulet braisé et sauce maison.",
#                 "Dîner & grillades",
#                 5500,
#                 "https://images.unsplash.com/photo-1532550907401-a500c9a57435?w=900",
#             ),
#             (
#                 "Poisson Braisé",
#                 "Poisson grillé, citron et accompagnement au choix.",
#                 "Dîner & grillades",
#                 6000,
#                 "https://images.unsplash.com/photo-1519708227418-c8fd9a32b7a2?w=900",
#             ),
#             (
#                 "Brochettes de viande",
#                 "Brochettes marinées et grillées à la commande.",
#                 "Dîner & grillades",
#                 3500,
#                 "https://images.unsplash.com/photo-1529193591184-b1d58069ecdd?w=900",
#             ),
#             (
#                 "Brochettes de poulet",
#                 "Morceaux de poulet marinés et grillés.",
#                 "Dîner & grillades",
#                 3000,
#                 "https://images.unsplash.com/photo-1532550907401-a500c9a57435?w=900",
#             ),
#             (
#                 "Côtelettes grillées",
#                 "Côtelettes assaisonnées, grillées et accompagnées.",
#                 "Dîner & grillades",
#                 6500,
#                 "https://images.unsplash.com/photo-1544025162-d76694265947?w=900",
#             ),
#             (
#                 "Hamburger maison",
#                 "Pain, steak, crudités et sauce maison.",
#                 "Dîner & grillades",
#                 3500,
#                 "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=900",
#             ),
#             (
#                 "Sandwich viande",
#                 "Pain garni de viande grillée et crudités.",
#                 "Dîner & grillades",
#                 2500,
#                 "/static/assets/food/sandwich-viande.webp",
#             ),
#             (
#                 "Omelette garnie",
#                 "Omelette aux légumes, servie avec pain ou frites.",
#                 "Dîner & grillades",
#                 2000,
#                 "https://images.unsplash.com/photo-1525351484163-7529414344d8?w=900",
#             ),
#             (
#                 "Thiakry / Dégué",
#                 "Couscous de mil au lait caillé, légèrement sucré.",
#                 "Desserts",
#                 1500,
#                 "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=900",
#             ),
#             (
#                 "Salade de fruits",
#                 "Assortiment de fruits frais de saison.",
#                 "Desserts",
#                 2000,
#                 "https://images.unsplash.com/photo-1490474418585-ba9bad8fd0ea?w=900",
#             ),
#             (
#                 "Crêpes maison",
#                 "Crêpes servies avec garniture au choix.",
#                 "Desserts",
#                 1500,
#                 "https://images.unsplash.com/photo-1519676867240-f03562e64548?w=900",
#             ),
#             (
#                 "Glace",
#                 "Parfum selon disponibilité.",
#                 "Desserts",
#                 1500,
#                 "/static/assets/food/glace-chocolat.webp",
#             ),
#             (
#                 "Mousse au chocolat",
#                 "Dessert chocolaté, texture légère et fondante.",
#                 "Desserts",
#                 2000,
#                 "https://images.unsplash.com/photo-1541783245831-57d6fb0926d3?w=900",
#             ),
#             (
#                 "Banane caramélisée",
#                 "Banane poêlée et caramélisée.",
#                 "Desserts",
#                 1800,
#                 "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=900",
#             ),
#             (
#                 "Salade de mangue",
#                 "Mangue fraîche découpée, selon saison.",
#                 "Desserts",
#                 1500,
#                 "https://images.unsplash.com/photo-1553279768-865429fa0078?w=900",
#             ),
#         ]

#         # Charger les produits existants une seule fois.
#         existing_products = {
#             product.name: product
#             for product in db.scalars(select(Product)).all()
#         }

#         for name, description, category, price, image_url in menu_items:
#             product = existing_products.get(name)

#             if product is None:
#                 product = Product(
#                     name=name,
#                     description=description,
#                     category=category,
#                     price=price,
#                     image_url=image_url,
#                     available=True,
#                 )
#                 db.add(product)
#             else:
#                 # Actualiser description, catégorie et image.
#                 # Ne pas écraser les prix déjà validés dans l'administration.
#                 product.description = description
#                 product.category = category
#                 product.image_url = image_url
#                 product.available = True

#         # Retirer les anciens exemples de la première maquette.
#         old_names = [
#             "Dibi mouton",
#             "Poulet braisé",
#             "Yassa poulet",
#             "Brochettes",
#             "Thiéboudienne",
#         ]

#         old_products = db.scalars(
#             select(Product).where(Product.name.in_(old_names))
#         ).all()

#         for old_product in old_products:
#             db.delete(old_product)

#         # Créer les tables du restaurant uniquement si elles n'existent pas.
#         table_count = db.scalar(select(func.count(RestaurantTable.id))) or 0

#         if table_count == 0:
#             db.add_all(
#                 [RestaurantTable(number=number) for number in range(1, 16)]
#             )

#         db.commit()

#     except Exception:
#         db.rollback()
#         raise
#     finally:
#         db.close()


# # ============================================================
# # SANTÉ DE L'API
# # ============================================================

# @app.get("/api/health")
# def health():
#     return {
#         "status": "ok",
#         "service": "Chez Ketchup API",
#     }


# # ============================================================
# # PRODUITS
# # ============================================================

# def product_out(product):
#     return {
#         "id": product.id,
#         "name": product.name,
#         "description": product.description,
#         "category": product.category,
#         "price": product.price,
#         "image_url": product.image_url,
#         "available": product.available,
#     }


# @app.get("/api/products")
# def list_products(
#     category: str | None = None,
#     db: Session = Depends(get_db),
# ):
#     query = select(Product).where(Product.available.is_(True))

#     if category:
#         query = query.where(Product.category == category)

#     products = db.scalars(
#         query.order_by(Product.category, Product.name)
#     ).all()

#     return [product_out(product) for product in products]


# # ============================================================
# # COMMANDES
# # ============================================================

# def order_out(order):
#     return {
#         "id": order.id,
#         "receipt_number": f"CK-{order.id:06d}",
#         "customer_name": order.customer_name,
#         "phone": order.phone,
#         "table_number": order.table_number,
#         "order_type": order.order_type,
#         "notes": order.notes,
#         "total": order.total,
#         "status": order.status,
#         "payment_method": order.payment_method,
#         "payment_status": order.payment_status,
#         "created_at": order.created_at.isoformat(),
#         "items": [
#             {
#                 "product_name": item.product_name,
#                 "quantity": item.quantity,
#                 "unit_price": item.unit_price,
#             }
#             for item in order.items
#         ],
#     }


# @app.post("/api/orders", status_code=201)
# def create_order(
#     payload: OrderCreate,
#     db: Session = Depends(get_db),
# ):
#     if payload.order_type not in {
#         "sur_place",
#         "a_emporter",
#         "livraison",
#     }:
#         raise HTTPException(status_code=400, detail="Type de commande invalide")

#     order = Order(
#         customer_name=payload.customer_name or "Client",
#         phone=payload.phone,
#         table_number=payload.table_number,
#         order_type=payload.order_type,
#         notes=payload.notes,
#         total=0,
#         payment_method=payload.payment_method,
#     )

#     total_amount = 0

#     for item in payload.items:
#         product = db.get(Product, item.product_id)

#         if not product or not product.available:
#             raise HTTPException(
#                 status_code=400,
#                 detail=f"Produit indisponible : {item.product_id}",
#             )

#         if item.quantity <= 0:
#             raise HTTPException(
#                 status_code=400,
#                 detail="La quantité doit être supérieure à zéro.",
#             )

#         total_amount += product.price * item.quantity

#         order.items.append(
#             OrderItem(
#                 product_id=product.id,
#                 product_name=product.name,
#                 quantity=item.quantity,
#                 unit_price=product.price,
#             )
#         )

#     order.total = total_amount

#     db.add(order)
#     db.commit()
#     db.refresh(order)

#     return order_out(order)


# # ============================================================
# # RÉSERVATIONS
# # ============================================================

# @app.post("/api/reservations", status_code=201)
# def create_reservation(
#     payload: ReservationCreate,
#     db: Session = Depends(get_db),
# ):
#     reservation = Reservation(**payload.model_dump())

#     db.add(reservation)
#     db.commit()
#     db.refresh(reservation)

#     return {
#         "message": "Demande de réservation reçue. Le restaurant doit la confirmer.",
#         "id": reservation.id,
#     }


# # ============================================================
# # AUTHENTIFICATION ADMIN
# # ============================================================

# @app.post("/api/admin/login")
# def admin_login(data: dict):
#     username = os.getenv("ADMIN_USERNAME", "admin")
#     password = os.getenv("ADMIN_PASSWORD", "ChangeMe123!")

#     if (
#         data.get("username") != username
#         or data.get("password") != password
#     ):
#         raise HTTPException(
#             status_code=401,
#             detail="Identifiants incorrects",
#         )

#     return {
#         "access_token": create_token(username),
#         "token_type": "bearer",
#     }


# # ============================================================
# # TABLEAU DE BORD ADMIN
# # ============================================================

# @app.get("/api/admin/summary")
# def admin_summary(
#     _: str = Depends(require_admin),
#     db: Session = Depends(get_db),
# ):
#     orders = db.scalars(
#         select(Order).order_by(Order.created_at.desc()).limit(100)
#     ).all()

#     revenue = (
#         db.scalar(
#             select(func.coalesce(func.sum(Order.total), 0)).where(
#                 Order.payment_status == "paye"
#             )
#         )
#         or 0
#     )

#     products = db.scalars(
#         select(Product).order_by(Product.category, Product.name)
#     ).all()

#     return {
#         "orders_count": db.scalar(select(func.count(Order.id))) or 0,
#         "pending_count": (
#             db.scalar(
#                 select(func.count(Order.id)).where(
#                     Order.status == "en_attente"
#                 )
#             )
#             or 0
#         ),
#         "confirmed_revenue": revenue,
#         "products": [product_out(product) for product in products],
#         "orders": [order_out(order) for order in orders],
#     }


# # ============================================================
# # ADMIN - GESTION DES PRODUITS
# # ============================================================

# @app.post("/api/admin/products", status_code=201)
# def add_product(
#     payload: ProductCreate,
#     _: str = Depends(require_admin),
#     db: Session = Depends(get_db),
# ):
#     product = Product(**payload.model_dump())

#     db.add(product)
#     db.commit()
#     db.refresh(product)

#     return product_out(product)


# @app.patch("/api/admin/products/{product_id}")
# def update_product(
#     product_id: int,
#     payload: ProductCreate,
#     _: str = Depends(require_admin),
#     db: Session = Depends(get_db),
# ):
#     product = db.get(Product, product_id)

#     if not product:
#         raise HTTPException(status_code=404, detail="Produit introuvable")

#     for key, value in payload.model_dump().items():
#         setattr(product, key, value)

#     db.commit()
#     db.refresh(product)

#     return product_out(product)


# @app.delete("/api/admin/products/{product_id}")
# def delete_product(
#     product_id: int,
#     _: str = Depends(require_admin),
#     db: Session = Depends(get_db),
# ):
#     product = db.get(Product, product_id)

#     if not product:
#         raise HTTPException(status_code=404, detail="Produit introuvable")

#     product.available = False
#     db.commit()

#     return {"message": "Produit désactivé"}


# # ============================================================
# # ADMIN - STATUT DES COMMANDES ET PAIEMENTS
# # ============================================================

# @app.patch("/api/admin/orders/{order_id}/status")
# def update_order_status(
#     order_id: int,
#     payload: StatusUpdate,
#     _: str = Depends(require_admin),
#     db: Session = Depends(get_db),
# ):
#     allowed = {
#         "en_attente",
#         "acceptee",
#         "en_preparation",
#         "prete",
#         "servie",
#         "annulee",
#     }

#     if payload.status not in allowed:
#         raise HTTPException(status_code=400, detail="Statut invalide")

#     order = db.get(Order, order_id)

#     if not order:
#         raise HTTPException(status_code=404, detail="Commande introuvable")

#     order.status = payload.status
#     db.commit()
#     db.refresh(order)

#     return order_out(order)


# @app.patch("/api/admin/orders/{order_id}/payment")
# def update_payment_status(
#     order_id: int,
#     payload: PaymentStatusUpdate,
#     _: str = Depends(require_admin),
#     db: Session = Depends(get_db),
# ):
#     allowed = {
#         "non_paye",
#         "a_verifier",
#         "paye",
#         "echec",
#         "rembourse",
#     }

#     if payload.payment_status not in allowed:
#         raise HTTPException(
#             status_code=400,
#             detail="Statut de paiement invalide",
#         )

#     order = db.get(Order, order_id)

#     if not order:
#         raise HTTPException(status_code=404, detail="Commande introuvable")

#     order.payment_status = payload.payment_status
#     db.commit()
#     db.refresh(order)

#     return order_out(order)


# # ============================================================
# # REÇUS PDF ET WHATSAPP
# # ============================================================

# def receipt_signature(order_id: int):
#     secret = os.getenv("SECRET_KEY", "dev-only-change-me").encode()
#     return hmac.new(
#         secret,
#         str(order_id).encode(),
#         hashlib.sha256,
#     ).hexdigest()


# def valid_receipt_token(order_id: int, token: str):
#     return hmac.compare_digest(
#         receipt_signature(order_id),
#         token or "",
#     )


# @app.get("/api/admin/orders/{order_id}/receipt-link")
# def admin_receipt_link(
#     order_id: int,
#     _: str = Depends(require_admin),
#     db: Session = Depends(get_db),
# ):
#     order = db.get(Order, order_id)

#     if not order:
#         raise HTTPException(status_code=404, detail="Commande introuvable")

#     if order.payment_status != "paye":
#         raise HTTPException(
#             status_code=409,
#             detail="Le reçu est disponible après validation du paiement",
#         )

#     token = receipt_signature(order.id)
#     base = os.getenv(
#         "PUBLIC_BASE_URL",
#         "https://chez-ketchup-dakar.onrender.com",
#     ).rstrip("/")

#     url = f"{base}/api/receipts/{order.id}.pdf?token={token}"
#     whatsapp_text = quote(
#         f"Bonjour {order.customer_name}, voici votre reçu Chez Ketchup : {url}"
#     )
#     phone = "".join(char for char in (order.phone or "") if char.isdigit())

#     return {
#         "receipt_number": f"CK-{order.id:06d}",
#         "url": url,
#         "whatsapp": f"https://wa.me/{phone}?text={whatsapp_text}",
#     }


# @app.post("/api/admin/orders/{order_id}/send-receipt-whatsapp")
# def send_receipt_whatsapp(
#     order_id: int,
#     _: str = Depends(require_admin),
#     db: Session = Depends(get_db),
# ):
#     """Envoie le reçu PDF comme document via WhatsApp Business Cloud API."""

#     order = db.get(Order, order_id)

#     if not order:
#         raise HTTPException(status_code=404, detail="Commande introuvable")

#     if order.payment_status != "paye":
#         raise HTTPException(
#             status_code=409,
#             detail="Validez d'abord le paiement avant l'envoi du reçu",
#         )

#     access_token = os.getenv("WHATSAPP_ACCESS_TOKEN", "").strip()
#     phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip()
#     api_version = os.getenv("WHATSAPP_API_VERSION", "v22.0").strip()

#     if not access_token or not phone_number_id:
#         raise HTTPException(
#             status_code=503,
#             detail=(
#                 "WhatsApp Business Cloud API n'est pas configurée. "
#                 "Ajoutez WHATSAPP_ACCESS_TOKEN et WHATSAPP_PHONE_NUMBER_ID dans Render."
#             ),
#         )

#     recipient = "".join(
#         char for char in (order.phone or "") if char.isdigit()
#     )

#     if recipient.startswith("00"):
#         recipient = recipient[2:]

#     if len(recipient) == 9:
#         recipient = "221" + recipient

#     if not recipient.startswith("221") or len(recipient) != 12:
#         raise HTTPException(
#             status_code=400,
#             detail=(
#                 "Numéro client invalide. Utilisez un numéro sénégalais "
#                 "au format +221XXXXXXXXX."
#             ),
#         )

#     base = os.getenv(
#         "PUBLIC_BASE_URL",
#         "https://chez-ketchup-dakar.onrender.com",
#     ).rstrip("/")

#     token = receipt_signature(order.id)
#     pdf_url = f"{base}/api/receipts/{order.id}.pdf?token={token}"

#     payload = {
#         "messaging_product": "whatsapp",
#         "recipient_type": "individual",
#         "to": recipient,
#         "type": "document",
#         "document": {
#             "link": pdf_url,
#             "filename": f"Recu_Chez_Ketchup_CK-{order.id:06d}.pdf",
#             "caption": (
#                 f"Bonjour {order.customer_name}, voici votre reçu "
#                 "Chez Ketchup. Merci pour votre confiance !"
#             ),
#         },
#     }

#     url = (
#         f"https://graph.facebook.com/"
#         f"{api_version}/{phone_number_id}/messages"
#     )

#     request = urllib.request.Request(
#         url,
#         data=json.dumps(payload).encode("utf-8"),
#         headers={
#             "Authorization": f"Bearer {access_token}",
#             "Content-Type": "application/json",
#         },
#         method="POST",
#     )

#     try:
#         with urllib.request.urlopen(request, timeout=20) as response:
#             result = json.loads(response.read().decode("utf-8"))

#     except urllib.error.HTTPError as exc:
#         detail = exc.read().decode("utf-8", "replace")
#         raise HTTPException(
#             status_code=502,
#             detail=f"Échec WhatsApp Business : {detail[:700]}",
#         )

#     except Exception as exc:
#         raise HTTPException(
#             status_code=502,
#             detail=f"Impossible de joindre WhatsApp Business : {str(exc)[:300]}",
#         )

#     messages = result.get("messages") or [{}]

#     return {
#         "message": "Reçu PDF envoyé au client sur WhatsApp.",
#         "message_id": messages[0].get("id"),
#         "receipt_number": f"CK-{order.id:06d}",
#     }


# @app.get("/api/receipts/{order_id}.pdf")
# def public_receipt_pdf(
#     order_id: int,
#     token: str,
#     db: Session = Depends(get_db),
# ):
#     order = db.get(Order, order_id)

#     if (
#         not order
#         or order.payment_status != "paye"
#         or not valid_receipt_token(order_id, token)
#     ):
#         raise HTTPException(
#             status_code=404,
#             detail="Reçu introuvable ou paiement non confirmé",
#         )

#     buffer = io.BytesIO()
#     pdf = canvas.Canvas(buffer, pagesize=A4)
#     width, height = A4

#     pdf.setTitle(f"Reçu Chez Ketchup CK-{order.id:06d}")

#     pdf.setFillColorRGB(0.08, 0.08, 0.07)
#     pdf.rect(0, height - 125, width, 125, fill=1, stroke=0)

#     pdf.setFillColorRGB(0.84, 0.68, 0.38)
#     pdf.setFont("Helvetica-Bold", 22)
#     pdf.drawString(48, height - 58, "CHEZ KETCHUP")

#     pdf.setFillColorRGB(1, 1, 1)
#     pdf.setFont("Helvetica", 10)
#     pdf.drawString(48, height - 82, "BOUCHERIE & RESTAURANT — DAKAR")

#     y = height - 165
#     pdf.setFillColorRGB(0.12, 0.12, 0.11)
#     pdf.setFont("Helvetica-Bold", 18)
#     pdf.drawString(48, y, "REÇU DE COMMANDE")

#     y -= 34
#     pdf.setFont("Helvetica", 11)
#     pdf.drawString(48, y, f"N° reçu : CK-{order.id:06d}")

#     y -= 20
#     pdf.drawString(
#         48,
#         y,
#         f"Date : {order.created_at.strftime('%d/%m/%Y %H:%M')}",
#     )

#     y -= 20
#     pdf.drawString(48, y, f"Client : {order.customer_name}")

#     y -= 20
#     pdf.drawString(
#         48,
#         y,
#         f"Type : {order.order_type.replace('_', ' ')}",
#     )

#     y -= 32
#     pdf.setFont("Helvetica-Bold", 10)
#     pdf.drawString(48, y, "ARTICLE")
#     pdf.drawRightString(width - 48, y, "TOTAL")

#     y -= 12
#     pdf.line(48, y, width - 48, y)
#     y -= 22
#     pdf.setFont("Helvetica", 10)

#     for item in order.items:
#         pdf.drawString(
#             48,
#             y,
#             f"{item.quantity} x {item.product_name}",
#         )
#         item_total = item.quantity * item.unit_price
#         pdf.drawRightString(
#             width - 48,
#             y,
#             f"{item_total:,} FCFA".replace(",", " "),
#         )
#         y -= 22

#     y -= 10
#     pdf.line(48, y, width - 48, y)
#     y -= 30

#     pdf.setFont("Helvetica-Bold", 14)
#     pdf.drawString(48, y, "TOTAL PAYÉ")
#     pdf.drawRightString(
#         width - 48,
#         y,
#         f"{order.total:,} FCFA".replace(",", " "),
#     )

#     y -= 28
#     pdf.setFillColorRGB(0.12, 0.48, 0.27)
#     pdf.setFont("Helvetica-Bold", 11)
#     pdf.drawString(48, y, "PAIEMENT VALIDÉ")

#     pdf.setFillColorRGB(0.35, 0.35, 0.35)
#     pdf.setFont("Helvetica", 9)
#     pdf.drawString(
#         48,
#         55,
#         "Merci pour votre confiance. Chez Ketchup — Ouest Foire, Dakar.",
#     )

#     receipt_url = (
#         f"{os.getenv('PUBLIC_BASE_URL', 'https://chez-ketchup-dakar.onrender.com').rstrip('/')}"
#         f"/api/receipts/{order.id}.pdf?token={token}"
#     )

#     qr_image = qrcode.make(receipt_url)
#     qr_buffer = io.BytesIO()
#     qr_image.save(qr_buffer, format="PNG")
#     qr_buffer.seek(0)

#     from reportlab.lib.utils import ImageReader

#     pdf.drawImage(
#         ImageReader(qr_buffer),
#         width - 145,
#         65,
#         width=90,
#         height=90,
#         mask="auto",
#     )

#     pdf.save()
#     buffer.seek(0)

#     return StreamingResponse(
#         buffer,
#         media_type="application/pdf",
#         headers={
#             "Content-Disposition": (
#                 f"inline; filename=CK-{order.id:06d}.pdf"
#             )
#         },
#     )


# # ============================================================
# # ADMIN - RÉSERVATIONS
# # ============================================================

# @app.get("/api/admin/reservations")
# def list_reservations(
#     _: str = Depends(require_admin),
#     db: Session = Depends(get_db),
# ):
#     rows = db.scalars(
#         select(Reservation).order_by(Reservation.created_at.desc())
#     ).all()

#     return [
#         {
#             "id": reservation.id,
#             "customer_name": reservation.customer_name,
#             "phone": reservation.phone,
#             "reservation_date": reservation.reservation_date,
#             "guests": reservation.guests,
#             "notes": reservation.notes,
#             "status": reservation.status,
#             "created_at": reservation.created_at.isoformat(),
#         }
#         for reservation in rows
#     ]


# @app.patch("/api/admin/reservations/{reservation_id}/status")
# def update_reservation_status(
#     reservation_id: int,
#     payload: StatusUpdate,
#     _: str = Depends(require_admin),
#     db: Session = Depends(get_db),
# ):
#     allowed = {
#         "a_confirmer",
#         "confirmee",
#         "refusee",
#         "annulee",
#     }

#     if payload.status not in allowed:
#         raise HTTPException(
#             status_code=400,
#             detail="Statut de réservation invalide",
#         )

#     reservation = db.get(Reservation, reservation_id)

#     if not reservation:
#         raise HTTPException(
#             status_code=404,
#             detail="Réservation introuvable",
#         )

#     reservation.status = payload.status
#     db.commit()
#     db.refresh(reservation)

#     return {
#         "id": reservation.id,
#         "status": reservation.status,
#     }


# # ============================================================
# # QR CODE DES TABLES
# # ============================================================

# @app.get("/api/tables/{number}/qr")
# def table_qr(
#     number: int,
#     _: str = Depends(require_admin),
# ):
#     base = os.getenv(
#         "PUBLIC_BASE_URL",
#         "http://127.0.0.1:8000",
#     ).rstrip("/")

#     image = qrcode.make(f"{base}/?table={number}")
#     buffer = io.BytesIO()
#     image.save(buffer, format="PNG")
#     buffer.seek(0)

#     return StreamingResponse(
#         buffer,
#         media_type="image/png",
#         headers={
#             "Content-Disposition": f"inline; filename=table-{number}.png"
#         },
#     )
import os
import io
import logging
import json
import hmac
import hashlib
import urllib.request
import urllib.error
from pathlib import Path
from urllib.parse import quote

import qrcode
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from dotenv import load_dotenv
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from .database import Base, engine, get_db
from .models import Product, Order, OrderItem, Reservation, RestaurantTable
from .schemas import (
    ProductCreate,
    OrderCreate,
    ReservationCreate,
    StatusUpdate,
    PaymentStatusUpdate,
)
from .security import create_token, require_admin
from .chatbot_routes import router as chatbot_router


logger = logging.getLogger(__name__)


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on", "oui"}


def sync_chroma_menu_safely(db: Session):
    """
    Synchronisation explicite SQL -> ChromaDB.
    Une erreur Gemini (dont HTTP 429) ne bloque jamais l'API.
    """
    try:
        from .chroma_store import sync_menu_from_db

        result = sync_menu_from_db(db)
        logger.info(
            "Synchronisation ChromaDB terminée : %s produits traités, "
            "%s documents supprimés.",
            result.get("indexed", 0),
            result.get("deleted", 0),
        )
        return {"ok": True, **result}

    except Exception as exc:
        message = str(exc)
        if "429" in message or "quota" in message.lower() or "RESOURCE_EXHAUSTED" in message:
            logger.warning(
                "Synchronisation ChromaDB reportée : quota Gemini Embeddings "
                "indisponible. Le menu SQL reste opérationnel. Détail : %s",
                message[:700],
            )
        else:
            logger.exception("Échec de la synchronisation SQL vers ChromaDB.")
        return {"ok": False, "error": message[:1000]}


def sync_after_product_change(db: Session):
    """
    Synchronise après une modification admin seulement si l'option est activée.
    Désactivée par défaut pour éviter de consommer le quota à chaque modification.
    """
    if not _env_bool("CHROMA_SYNC_ON_PRODUCT_CHANGE", False):
        logger.info(
            "Synchronisation ChromaDB après modification ignorée "
            "(CHROMA_SYNC_ON_PRODUCT_CHANGE=false)."
        )
        return {"ok": False, "skipped": True}
    return sync_chroma_menu_safely(db)



# ============================================================
# CONFIGURATION
# ============================================================

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "static"

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Chez Ketchup API",
    version="1.0.0",
    description="API du menu QR et des commandes Chez Ketchup",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static",
)

# Active le chatbot FAQ sur /api/chatbot.
app.include_router(chatbot_router)


# ============================================================
# PAGES WEB
# ============================================================

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/admin", include_in_schema=False)
def admin_page():
    return FileResponse(STATIC_DIR / "admin.html")


# ============================================================
# INITIALISATION DU MENU ET DES TABLES
# ============================================================

@app.on_event("startup")
def seed_data():
    from .database import SessionLocal

    db = SessionLocal()

    try:
        menu_items = [
            (
                "Thiébou Dieune",
                "Riz au poisson, légumes et sauce tomate.",
                "Plats sénégalais",
                4500,
                "/static/assets/food/thiebou-dieune.webp",
            ),
            (
                "Domoda",
                "Plat mijoté en sauce tomate, servi avec du riz.",
                "Plats sénégalais",
                4000,
                "/static/assets/food/domoda.webp",
            ),
            (
                "Thiébou Guinar",
                "Riz accompagné de poulet et de légumes.",
                "Plats sénégalais",
                4500,
                "/static/assets/food/thiebou-guinar.webp",
            ),
            (
                "Soupou Kandia",
                "Sauce au gombo et poisson, accompagnée de riz.",
                "Plats sénégalais",
                5000,
                "/static/assets/food/soupou-kandia.webp",
            ),
            (
                "Yassa Dieune",
                "Poisson et sauce aux oignons, citron et moutarde.",
                "Plats sénégalais",
                4500,
                "/static/assets/food/yassa-dieune.webp",
            ),
            (
                "Thiébou Diaga",
                "Riz au poisson avec une garniture généreuse.",
                "Plats sénégalais",
                5500,
                "/static/assets/food/thiebou-diaga.webp",
            ),
            (
                "Steak de bœuf et frites",
                "Pièces de bœuf accompagnées de frites et de crudités.",
                "Dîner & grillades",
                5000,
                "/static/assets/food/steak-frites.webp",
            ),
            (
                "Mafé poisson",
                "Poisson servi avec une sauce onctueuse à l’arachide et du riz.",
                "Plats sénégalais",
                5000,
                "/static/assets/food/mafe-poisson.webp",
            ),
            (
                "Yassa poisson — plateau",
                "Poisson accompagné de riz, d’oignons citronnés et de garnitures.",
                "Plats sénégalais",
                6000,
                "/static/assets/food/yassa-poisson-plateau.webp",
            ),
            (
                "Petit plat maison",
                "Assortiment du jour avec riz, poisson et accompagnements selon disponibilité.",
                "Plats sénégalais",
                3500,
                "/static/assets/food/petit-plat.webp",
            ),
            (
                "Caldou maison",
                "Poisson servi avec une sauce citronnée et des légumes.",
                "Plats sénégalais",
                5000,
                "/static/assets/food/caldou-maison.webp",
            ),
            (
                "Poisson braisé — plateau",
                "Poisson grillé, riz et accompagnements maison.",
                "Dîner & grillades",
                6500,
                "/static/assets/food/poisson-braise-plateau.webp",
            ),
            (
                "Filet de poisson grillé",
                "Filet de poisson grillé, citron et accompagnement.",
                "Dîner & grillades",
                5500,
                "/static/assets/food/filet-poisson-grille.webp",
            ),
            (
                "Riz et sauce maison",
                "Riz accompagné d’une sauce mijotée et de garnitures.",
                "Plats sénégalais",
                4000,
                "/static/assets/food/riz-sauce-maison.webp",
            ),
            (
                "Mafé viande",
                "Sauce à l'arachide, viande et légumes, avec riz.",
                "Plats sénégalais",
                4500,
                "https://images.unsplash.com/photo-1547592180-85f173990554?w=900",
            ),
            (
                "Yassa Poulet",
                "Poulet mariné au citron et aux oignons, servi avec du riz.",
                "Plats sénégalais",
                4500,
                "https://images.unsplash.com/photo-1532550907401-a500c9a57435?w=900",
            ),
            (
                "Caldou",
                "Poisson mijoté dans une sauce légère aux légumes et citron.",
                "Plats sénégalais",
                5000,
                "https://images.unsplash.com/photo-1519708227418-c8fd9a32b7a2?w=900",
            ),
            (
                "Thiou Curry",
                "Viande ou poulet mijoté dans une sauce tomate aux légumes.",
                "Plats sénégalais",
                4500,
                "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=900",
            ),
            (
                "Riz au poisson blanc",
                "Riz parfumé accompagné de poisson et de légumes.",
                "Plats sénégalais",
                4500,
                "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=900",
            ),
            (
                "Ndambe",
                "Haricots mijotés à la tomate, traditionnellement servis avec du pain.",
                "Plats sénégalais",
                1500,
                "/static/assets/food/ndambe-maison.webp",
            ),
            (
                "Fondé",
                "Préparation traditionnelle à base de mil, selon la recette maison.",
                "Plats sénégalais",
                2000,
                "https://images.unsplash.com/photo-1490645935967-10de6ba17061?w=900",
            ),
            (
                "Lakh",
                "Bouillie de mil servie avec une préparation lactée sucrée.",
                "Plats sénégalais",
                2000,
                "/static/assets/food/lakh-maison.webp",
            ),
            (
                "Dibi Mouton",
                "Mouton grillé, oignons et moutarde, avec accompagnement.",
                "Dîner & grillades",
                6000,
                "https://images.unsplash.com/photo-1544025162-d76694265947?w=900",
            ),
            (
                "Dibi Poulet",
                "Poulet grillé et assaisonné, servi avec oignons.",
                "Dîner & grillades",
                5000,
                "https://images.unsplash.com/photo-1598103442097-8b74394b95c6?w=900",
            ),
            (
                "Poulet Braisé",
                "Poulet braisé et sauce maison.",
                "Dîner & grillades",
                5500,
                "https://images.unsplash.com/photo-1532550907401-a500c9a57435?w=900",
            ),
            (
                "Poisson Braisé",
                "Poisson grillé, citron et accompagnement au choix.",
                "Dîner & grillades",
                6000,
                "https://images.unsplash.com/photo-1519708227418-c8fd9a32b7a2?w=900",
            ),
            (
                "Brochettes de viande",
                "Brochettes marinées et grillées à la commande.",
                "Dîner & grillades",
                3500,
                "https://images.unsplash.com/photo-1529193591184-b1d58069ecdd?w=900",
            ),
            (
                "Brochettes de poulet",
                "Morceaux de poulet marinés et grillés.",
                "Dîner & grillades",
                3000,
                "https://images.unsplash.com/photo-1532550907401-a500c9a57435?w=900",
            ),
            (
                "Côtelettes grillées",
                "Côtelettes assaisonnées, grillées et accompagnées.",
                "Dîner & grillades",
                6500,
                "https://images.unsplash.com/photo-1544025162-d76694265947?w=900",
            ),
            (
                "Hamburger maison",
                "Pain, steak, crudités et sauce maison.",
                "Dîner & grillades",
                3500,
                "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=900",
            ),
            (
                "Sandwich viande",
                "Pain garni de viande grillée et crudités.",
                "Dîner & grillades",
                2500,
                "/static/assets/food/sandwich-viande.webp",
            ),
            (
                "Omelette garnie",
                "Omelette aux légumes, servie avec pain ou frites.",
                "Dîner & grillades",
                2000,
                "https://images.unsplash.com/photo-1525351484163-7529414344d8?w=900",
            ),
            (
                "Thiakry / Dégué",
                "Couscous de mil au lait caillé, légèrement sucré.",
                "Desserts",
                1500,
                "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=900",
            ),
            (
                "Salade de fruits",
                "Assortiment de fruits frais de saison.",
                "Desserts",
                2000,
                "https://images.unsplash.com/photo-1490474418585-ba9bad8fd0ea?w=900",
            ),
            (
                "Crêpes maison",
                "Crêpes servies avec garniture au choix.",
                "Desserts",
                1500,
                "https://images.unsplash.com/photo-1519676867240-f03562e64548?w=900",
            ),
            (
                "Glace",
                "Parfum selon disponibilité.",
                "Desserts",
                1500,
                "/static/assets/food/glace-chocolat.webp",
            ),
            (
                "Mousse au chocolat",
                "Dessert chocolaté, texture légère et fondante.",
                "Desserts",
                2000,
                "https://images.unsplash.com/photo-1541783245831-57d6fb0926d3?w=900",
            ),
            (
                "Banane caramélisée",
                "Banane poêlée et caramélisée.",
                "Desserts",
                1800,
                "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=900",
            ),
            (
                "Salade de mangue",
                "Mangue fraîche découpée, selon saison.",
                "Desserts",
                1500,
                "https://images.unsplash.com/photo-1553279768-865429fa0078?w=900",
            ),
        ]

        # Charger les produits existants une seule fois.
        existing_products = {
            product.name: product
            for product in db.scalars(select(Product)).all()
        }

        for name, description, category, price, image_url in menu_items:
            product = existing_products.get(name)

            if product is None:
                product = Product(
                    name=name,
                    description=description,
                    category=category,
                    price=price,
                    image_url=image_url,
                    available=True,
                )
                db.add(product)
            else:
                # Actualiser description, catégorie et image.
                # Ne pas écraser les prix déjà validés dans l'administration.
                product.description = description
                product.category = category
                product.image_url = image_url
                # Conserver la disponibilité définie par le gérant.

        # Retirer les anciens exemples de la première maquette.
        old_names = [
            "Dibi mouton",
            "Poulet braisé",
            "Yassa poulet",
            "Brochettes",
            "Thiéboudienne",
        ]

        old_products = db.scalars(
            select(Product).where(Product.name.in_(old_names))
        ).all()

        for old_product in old_products:
            db.delete(old_product)

        # Créer les tables du restaurant uniquement si elles n'existent pas.
        table_count = db.scalar(select(func.count(RestaurantTable.id))) or 0

        if table_count == 0:
            db.add_all(
                [RestaurantTable(number=number) for number in range(1, 16)]
            )

        db.commit()

        # Le menu SQL est initialisé indépendamment de ChromaDB.
        # Par défaut, aucune requête Gemini Embeddings n'est lancée au démarrage.
        if _env_bool("CHROMA_SYNC_ON_STARTUP", False):
            sync_chroma_menu_safely(db)
        else:
            logger.info(
                "Synchronisation ChromaDB au démarrage désactivée. "
                "Utilise /api/admin/chroma/sync après disponibilité du quota Gemini."
            )

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# ============================================================
# SYNCHRONISATION CHROMADB (ADMIN)
# ============================================================

@app.post("/api/admin/chroma/sync")
def admin_sync_chroma(
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Lance manuellement la synchronisation SQL -> ChromaDB.
    À utiliser lorsque le quota Gemini Embeddings est disponible.
    """
    result = sync_chroma_menu_safely(db)
    if not result.get("ok"):
        raise HTTPException(
            status_code=503,
            detail={
                "message": (
                    "Synchronisation ChromaDB non effectuée. "
                    "Vérifiez le quota Gemini Embeddings."
                ),
                "error": result.get("error", "Erreur inconnue"),
            },
        )
    return {
        "message": "Synchronisation ChromaDB terminée.",
        **result,
    }


@app.get("/api/admin/chroma/status")
def admin_chroma_status(
    _: str = Depends(require_admin),
):
    try:
        from .chroma_store import get_chroma_status
        return get_chroma_status()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"ChromaDB indisponible : {str(exc)[:500]}",
        )


# ============================================================
# SANTÉ DE L'API
# ============================================================

@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "Chez Ketchup API",
    }


# ============================================================
# PRODUITS
# ============================================================

def product_out(product):
    return {
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "category": product.category,
        "price": product.price,
        "image_url": product.image_url,
        "available": product.available,
    }


@app.get("/api/products")
def list_products(
    category: str | None = None,
    db: Session = Depends(get_db),
):
    query = select(Product).where(Product.available.is_(True))

    if category:
        query = query.where(Product.category == category)

    products = db.scalars(
        query.order_by(Product.category, Product.name)
    ).all()

    return [product_out(product) for product in products]


# ============================================================
# COMMANDES
# ============================================================

def order_out(order):
    return {
        "id": order.id,
        "receipt_number": f"CK-{order.id:06d}",
        "customer_name": order.customer_name,
        "phone": order.phone,
        "table_number": order.table_number,
        "order_type": order.order_type,
        "notes": order.notes,
        "total": order.total,
        "status": order.status,
        "payment_method": order.payment_method,
        "payment_status": order.payment_status,
        "created_at": order.created_at.isoformat(),
        "items": [
            {
                "product_name": item.product_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
            }
            for item in order.items
        ],
    }


@app.post("/api/orders", status_code=201)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
):
    if payload.order_type not in {
        "sur_place",
        "a_emporter",
        "livraison",
    }:
        raise HTTPException(status_code=400, detail="Type de commande invalide")

    order = Order(
        customer_name=payload.customer_name or "Client",
        phone=payload.phone,
        table_number=payload.table_number,
        order_type=payload.order_type,
        notes=payload.notes,
        total=0,
        payment_method=payload.payment_method,
    )

    total_amount = 0

    for item in payload.items:
        product = db.get(Product, item.product_id)

        if not product or not product.available:
            raise HTTPException(
                status_code=400,
                detail=f"Produit indisponible : {item.product_id}",
            )

        if item.quantity <= 0:
            raise HTTPException(
                status_code=400,
                detail="La quantité doit être supérieure à zéro.",
            )

        total_amount += product.price * item.quantity

        order.items.append(
            OrderItem(
                product_id=product.id,
                product_name=product.name,
                quantity=item.quantity,
                unit_price=product.price,
            )
        )

    order.total = total_amount

    db.add(order)
    db.commit()
    db.refresh(order)

    return order_out(order)


# ============================================================
# RÉSERVATIONS
# ============================================================

@app.post("/api/reservations", status_code=201)
def create_reservation(
    payload: ReservationCreate,
    db: Session = Depends(get_db),
):
    reservation = Reservation(**payload.model_dump())

    db.add(reservation)
    db.commit()
    db.refresh(reservation)

    return {
        "message": "Demande de réservation reçue. Le restaurant doit la confirmer.",
        "id": reservation.id,
    }


# ============================================================
# AUTHENTIFICATION ADMIN
# ============================================================

@app.post("/api/admin/login")
def admin_login(data: dict):
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_PASSWORD", "ChangeMe123!")

    if (
        data.get("username") != username
        or data.get("password") != password
    ):
        raise HTTPException(
            status_code=401,
            detail="Identifiants incorrects",
        )

    return {
        "access_token": create_token(username),
        "token_type": "bearer",
    }


# ============================================================
# TABLEAU DE BORD ADMIN
# ============================================================

@app.get("/api/admin/summary")
def admin_summary(
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
):
    orders = db.scalars(
        select(Order).order_by(Order.created_at.desc()).limit(100)
    ).all()

    revenue = (
        db.scalar(
            select(func.coalesce(func.sum(Order.total), 0)).where(
                Order.payment_status == "paye"
            )
        )
        or 0
    )

    products = db.scalars(
        select(Product).order_by(Product.category, Product.name)
    ).all()

    return {
        "orders_count": db.scalar(select(func.count(Order.id))) or 0,
        "pending_count": (
            db.scalar(
                select(func.count(Order.id)).where(
                    Order.status == "en_attente"
                )
            )
            or 0
        ),
        "confirmed_revenue": revenue,
        "products": [product_out(product) for product in products],
        "orders": [order_out(order) for order in orders],
    }


# ============================================================
# ADMIN - GESTION DES PRODUITS
# ============================================================

@app.post("/api/admin/products", status_code=201)
def add_product(
    payload: ProductCreate,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = Product(**payload.model_dump())

    db.add(product)
    db.commit()
    db.refresh(product)

    sync_after_product_change(db)

    return product_out(product)


@app.patch("/api/admin/products/{product_id}")
def update_product(
    product_id: int,
    payload: ProductCreate,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(status_code=404, detail="Produit introuvable")

    for key, value in payload.model_dump().items():
        setattr(product, key, value)

    db.commit()
    db.refresh(product)

    sync_after_product_change(db)

    return product_out(product)


@app.delete("/api/admin/products/{product_id}")
def delete_product(
    product_id: int,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(status_code=404, detail="Produit introuvable")

    product.available = False
    db.commit()

    sync_after_product_change(db)

    return {"message": "Produit désactivé"}


# ============================================================
# ADMIN - STATUT DES COMMANDES ET PAIEMENTS
# ============================================================

@app.patch("/api/admin/orders/{order_id}/status")
def update_order_status(
    order_id: int,
    payload: StatusUpdate,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
):
    allowed = {
        "en_attente",
        "acceptee",
        "en_preparation",
        "prete",
        "servie",
        "annulee",
    }

    if payload.status not in allowed:
        raise HTTPException(status_code=400, detail="Statut invalide")

    order = db.get(Order, order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")

    order.status = payload.status
    db.commit()
    db.refresh(order)

    return order_out(order)


@app.patch("/api/admin/orders/{order_id}/payment")
def update_payment_status(
    order_id: int,
    payload: PaymentStatusUpdate,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
):
    allowed = {
        "non_paye",
        "a_verifier",
        "paye",
        "echec",
        "rembourse",
    }

    if payload.payment_status not in allowed:
        raise HTTPException(
            status_code=400,
            detail="Statut de paiement invalide",
        )

    order = db.get(Order, order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")

    order.payment_status = payload.payment_status
    db.commit()
    db.refresh(order)

    return order_out(order)


# ============================================================
# REÇUS PDF ET WHATSAPP
# ============================================================

def receipt_signature(order_id: int):
    secret = os.getenv("SECRET_KEY", "dev-only-change-me").encode()
    return hmac.new(
        secret,
        str(order_id).encode(),
        hashlib.sha256,
    ).hexdigest()


def valid_receipt_token(order_id: int, token: str):
    return hmac.compare_digest(
        receipt_signature(order_id),
        token or "",
    )


@app.get("/api/admin/orders/{order_id}/receipt-link")
def admin_receipt_link(
    order_id: int,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
):
    order = db.get(Order, order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")

    if order.payment_status != "paye":
        raise HTTPException(
            status_code=409,
            detail="Le reçu est disponible après validation du paiement",
        )

    token = receipt_signature(order.id)
    base = os.getenv(
        "PUBLIC_BASE_URL",
        "https://chez-ketchup-dakar.onrender.com",
    ).rstrip("/")

    url = f"{base}/api/receipts/{order.id}.pdf?token={token}"
    whatsapp_text = quote(
        f"Bonjour {order.customer_name}, voici votre reçu Chez Ketchup : {url}"
    )
    phone = "".join(char for char in (order.phone or "") if char.isdigit())

    return {
        "receipt_number": f"CK-{order.id:06d}",
        "url": url,
        "whatsapp": f"https://wa.me/{phone}?text={whatsapp_text}",
    }


@app.post("/api/admin/orders/{order_id}/send-receipt-whatsapp")
def send_receipt_whatsapp(
    order_id: int,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Envoie le reçu PDF comme document via WhatsApp Business Cloud API."""

    order = db.get(Order, order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")

    if order.payment_status != "paye":
        raise HTTPException(
            status_code=409,
            detail="Validez d'abord le paiement avant l'envoi du reçu",
        )

    access_token = os.getenv("WHATSAPP_ACCESS_TOKEN", "").strip()
    phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip()
    api_version = os.getenv("WHATSAPP_API_VERSION", "v22.0").strip()

    if not access_token or not phone_number_id:
        raise HTTPException(
            status_code=503,
            detail=(
                "WhatsApp Business Cloud API n'est pas configurée. "
                "Ajoutez WHATSAPP_ACCESS_TOKEN et WHATSAPP_PHONE_NUMBER_ID dans Render."
            ),
        )

    recipient = "".join(
        char for char in (order.phone or "") if char.isdigit()
    )

    if recipient.startswith("00"):
        recipient = recipient[2:]

    if len(recipient) == 9:
        recipient = "221" + recipient

    if not recipient.startswith("221") or len(recipient) != 12:
        raise HTTPException(
            status_code=400,
            detail=(
                "Numéro client invalide. Utilisez un numéro sénégalais "
                "au format +221XXXXXXXXX."
            ),
        )

    base = os.getenv(
        "PUBLIC_BASE_URL",
        "https://chez-ketchup-dakar.onrender.com",
    ).rstrip("/")

    token = receipt_signature(order.id)
    pdf_url = f"{base}/api/receipts/{order.id}.pdf?token={token}"

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient,
        "type": "document",
        "document": {
            "link": pdf_url,
            "filename": f"Recu_Chez_Ketchup_CK-{order.id:06d}.pdf",
            "caption": (
                f"Bonjour {order.customer_name}, voici votre reçu "
                "Chez Ketchup. Merci pour votre confiance !"
            ),
        },
    }

    url = (
        f"https://graph.facebook.com/"
        f"{api_version}/{phone_number_id}/messages"
    )

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise HTTPException(
            status_code=502,
            detail=f"Échec WhatsApp Business : {detail[:700]}",
        )

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Impossible de joindre WhatsApp Business : {str(exc)[:300]}",
        )

    messages = result.get("messages") or [{}]

    return {
        "message": "Reçu PDF envoyé au client sur WhatsApp.",
        "message_id": messages[0].get("id"),
        "receipt_number": f"CK-{order.id:06d}",
    }


@app.get("/api/receipts/{order_id}.pdf")
def public_receipt_pdf(
    order_id: int,
    token: str,
    db: Session = Depends(get_db),
):
    order = db.get(Order, order_id)

    if (
        not order
        or order.payment_status != "paye"
        or not valid_receipt_token(order_id, token)
    ):
        raise HTTPException(
            status_code=404,
            detail="Reçu introuvable ou paiement non confirmé",
        )

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    pdf.setTitle(f"Reçu Chez Ketchup CK-{order.id:06d}")

    pdf.setFillColorRGB(0.08, 0.08, 0.07)
    pdf.rect(0, height - 125, width, 125, fill=1, stroke=0)

    pdf.setFillColorRGB(0.84, 0.68, 0.38)
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(48, height - 58, "CHEZ KETCHUP")

    pdf.setFillColorRGB(1, 1, 1)
    pdf.setFont("Helvetica", 10)
    pdf.drawString(48, height - 82, "BOUCHERIE & RESTAURANT — DAKAR")

    y = height - 165
    pdf.setFillColorRGB(0.12, 0.12, 0.11)
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(48, y, "REÇU DE COMMANDE")

    y -= 34
    pdf.setFont("Helvetica", 11)
    pdf.drawString(48, y, f"N° reçu : CK-{order.id:06d}")

    y -= 20
    pdf.drawString(
        48,
        y,
        f"Date : {order.created_at.strftime('%d/%m/%Y %H:%M')}",
    )

    y -= 20
    pdf.drawString(48, y, f"Client : {order.customer_name}")

    y -= 20
    pdf.drawString(
        48,
        y,
        f"Type : {order.order_type.replace('_', ' ')}",
    )

    y -= 32
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(48, y, "ARTICLE")
    pdf.drawRightString(width - 48, y, "TOTAL")

    y -= 12
    pdf.line(48, y, width - 48, y)
    y -= 22
    pdf.setFont("Helvetica", 10)

    for item in order.items:
        pdf.drawString(
            48,
            y,
            f"{item.quantity} x {item.product_name}",
        )
        item_total = item.quantity * item.unit_price
        pdf.drawRightString(
            width - 48,
            y,
            f"{item_total:,} FCFA".replace(",", " "),
        )
        y -= 22

    y -= 10
    pdf.line(48, y, width - 48, y)
    y -= 30

    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(48, y, "TOTAL PAYÉ")
    pdf.drawRightString(
        width - 48,
        y,
        f"{order.total:,} FCFA".replace(",", " "),
    )

    y -= 28
    pdf.setFillColorRGB(0.12, 0.48, 0.27)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(48, y, "PAIEMENT VALIDÉ")

    pdf.setFillColorRGB(0.35, 0.35, 0.35)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(
        48,
        55,
        "Merci pour votre confiance. Chez Ketchup — Ouest Foire, Dakar.",
    )

    receipt_url = (
        f"{os.getenv('PUBLIC_BASE_URL', 'https://chez-ketchup-dakar.onrender.com').rstrip('/')}"
        f"/api/receipts/{order.id}.pdf?token={token}"
    )

    qr_image = qrcode.make(receipt_url)
    qr_buffer = io.BytesIO()
    qr_image.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)

    from reportlab.lib.utils import ImageReader

    pdf.drawImage(
        ImageReader(qr_buffer),
        width - 145,
        65,
        width=90,
        height=90,
        mask="auto",
    )

    pdf.save()
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f"inline; filename=CK-{order.id:06d}.pdf"
            )
        },
    )


# ============================================================
# ADMIN - RÉSERVATIONS
# ============================================================

@app.get("/api/admin/reservations")
def list_reservations(
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(Reservation).order_by(Reservation.created_at.desc())
    ).all()

    return [
        {
            "id": reservation.id,
            "customer_name": reservation.customer_name,
            "phone": reservation.phone,
            "reservation_date": reservation.reservation_date,
            "guests": reservation.guests,
            "notes": reservation.notes,
            "status": reservation.status,
            "created_at": reservation.created_at.isoformat(),
        }
        for reservation in rows
    ]


@app.patch("/api/admin/reservations/{reservation_id}/status")
def update_reservation_status(
    reservation_id: int,
    payload: StatusUpdate,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
):
    allowed = {
        "a_confirmer",
        "confirmee",
        "refusee",
        "annulee",
    }

    if payload.status not in allowed:
        raise HTTPException(
            status_code=400,
            detail="Statut de réservation invalide",
        )

    reservation = db.get(Reservation, reservation_id)

    if not reservation:
        raise HTTPException(
            status_code=404,
            detail="Réservation introuvable",
        )

    reservation.status = payload.status
    db.commit()
    db.refresh(reservation)

    return {
        "id": reservation.id,
        "status": reservation.status,
    }


# ============================================================
# QR CODE DES TABLES
# ============================================================

@app.get("/api/tables/{number}/qr")
def table_qr(
    number: int,
    _: str = Depends(require_admin),
):
    base = os.getenv(
        "PUBLIC_BASE_URL",
        "http://127.0.0.1:8000",
    ).rstrip("/")

    image = qrcode.make(f"{base}/?table={number}")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="image/png",
        headers={
            "Content-Disposition": f"inline; filename=table-{number}.png"
        },
    )
