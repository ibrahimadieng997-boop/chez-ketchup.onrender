import os, io, qrcode, hmac, hashlib, json, urllib.request, urllib.error
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select, func, String, Integer, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from dotenv import load_dotenv
from .database import Base, engine, get_db
from .models import Product, Order, OrderItem, Reservation, RestaurantTable
from .schemas import ProductCreate, OrderCreate, ReservationCreate, StatusUpdate, PaymentStatusUpdate
from .security import create_token, require_admin
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

load_dotenv()

class WhatsAppReceiptDelivery(Base):
    """Suivi idempotent de l'envoi du reçu WhatsApp pour chaque commande."""
    __tablename__ = "whatsapp_receipt_deliveries"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    status: Mapped[str] = mapped_column(String(30), default="pending")
    message_id: Mapped[str | None] = mapped_column(String(180), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Chez Ketchup API", version="1.0.0", description="API du menu QR et des commandes Chez Ketchup")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])
ROOT = Path(__file__).resolve().parent.parent
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

@app.get("/", include_in_schema=False)
def home(): return FileResponse(ROOT / "static" / "index.html")

@app.get("/admin", include_in_schema=False)
def admin_page(): return FileResponse(ROOT / "static" / "admin.html")

@app.on_event("startup")
def seed_data():
    from .database import SessionLocal
    db = SessionLocal()
    try:

        menu_items = [
            ("Thiébou Dieune","Riz au poisson, légumes et sauce tomate.","Plats sénégalais",4500,"/static/assets/food/thiebou-dieune.webp"),
            ("Domoda","Plat mijoté en sauce tomate, servi avec du riz.","Plats sénégalais",4000,"/static/assets/food/domoda.webp"),
            ("Thiébou Guinar","Riz accompagné de poulet et de légumes.","Plats sénégalais",4500,"/static/assets/food/thiebou-guinar.webp"),
            ("Soupou Kandia","Sauce au gombo et poisson, accompagnée de riz.","Plats sénégalais",5000,"/static/assets/food/soupou-kandia.webp"),
            ("Yassa Dieune","Poisson et sauce aux oignons, citron et moutarde.","Plats sénégalais",4500,"/static/assets/food/yassa-dieune.webp"),
            ("Thiébou Diaga","Riz au poisson avec une garniture généreuse.","Plats sénégalais",5500,"/static/assets/food/thiebou-diaga.webp"),
            ("Mafé viande","Sauce à l'arachide, viande et légumes, avec riz.","Plats sénégalais",4500,"https://images.unsplash.com/photo-1547592180-85f173990554?w=900"),
            ("Yassa Poulet","Poulet mariné au citron et aux oignons, servi avec du riz.","Plats sénégalais",4500,"https://images.unsplash.com/photo-1532550907401-a500c9a57435?w=900"),
            ("Caldou","Poisson mijoté dans une sauce légère aux légumes et citron.","Plats sénégalais",5000,"https://images.unsplash.com/photo-1519708227418-c8fd9a32b7a2?w=900"),
            ("Thiou Curry","Viande ou poulet mijoté dans une sauce tomate aux légumes.","Plats sénégalais",4500,"https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=900"),
            ("Riz au poisson blanc","Riz parfumé accompagné de poisson et de légumes.","Plats sénégalais",4500,"https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=900"),
            ("Ndambe","Haricots mijotés à la tomate, traditionnellement servis avec du pain.","Plats sénégalais",1500,"https://images.unsplash.com/photo-1515543904379-3d757938e885?w=900"),
            ("Fondé","Préparation traditionnelle à base de mil, selon la recette maison.","Plats sénégalais",2000,"https://images.unsplash.com/photo-1490645935967-10de6ba17061?w=900"),
            ("Lakh","Bouillie de mil servie avec une préparation lactée sucrée.","Plats sénégalais",2000,"https://images.unsplash.com/photo-1517673132405-a56a62b18caf?w=900"),
            ("Dibi Mouton","Mouton grillé, oignons et moutarde, avec accompagnement.","Dîner & grillades",6000,"https://images.unsplash.com/photo-1544025162-d76694265947?w=900"),
            ("Dibi Poulet","Poulet grillé et assaisonné, servi avec oignons.","Dîner & grillades",5000,"https://images.unsplash.com/photo-1598103442097-8b74394b95c6?w=900"),
            ("Poulet Braisé","Poulet braisé et sauce maison.","Dîner & grillades",5500,"https://images.unsplash.com/photo-1532550907401-a500c9a57435?w=900"),
            ("Poisson Braisé","Poisson grillé, citron et accompagnement au choix.","Dîner & grillades",6000,"https://images.unsplash.com/photo-1519708227418-c8fd9a32b7a2?w=900"),
            ("Brochettes de viande","Brochettes marinées et grillées à la commande.","Dîner & grillades",3500,"https://images.unsplash.com/photo-1529193591184-b1d58069ecdd?w=900"),
            ("Brochettes de poulet","Morceaux de poulet marinés et grillés.","Dîner & grillades",3000,"https://images.unsplash.com/photo-1532550907401-a500c9a57435?w=900"),
            ("Côtelettes grillées","Côtelettes assaisonnées, grillées et accompagnées.","Dîner & grillades",6500,"https://images.unsplash.com/photo-1544025162-d76694265947?w=900"),
            ("Hamburger maison","Pain, steak, crudités et sauce maison.","Dîner & grillades",3500,"https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=900"),
            ("Sandwich viande","Pain garni de viande grillée et crudités.","Dîner & grillades",2500,"https://images.unsplash.com/photo-1553909489-cd47e0ef937f?w=900"),
            ("Omelette garnie","Omelette aux légumes, servie avec pain ou frites.","Dîner & grillades",2000,"https://images.unsplash.com/photo-1525351484163-7529414344d8?w=900"),
            ("Thiakry / Dégué","Couscous de mil au lait caillé, légèrement sucré.","Desserts",1500,"https://images.unsplash.com/photo-1488477181946-6428a0291777?w=900"),
            ("Salade de fruits","Assortiment de fruits frais de saison.","Desserts",2000,"https://images.unsplash.com/photo-1490474418585-ba9bad8fd0ea?w=900"),
            ("Crêpes maison","Crêpes servies avec garniture au choix.","Desserts",1500,"https://images.unsplash.com/photo-1519676867240-f03562e64548?w=900"),
            ("Glace","Parfum selon disponibilité.","Desserts",1500,"https://images.unsplash.com/photo-1501446529957-6226bd447c46?w=900"),
            ("Mousse au chocolat","Dessert chocolaté, texture légère et fondante.","Desserts",2000,"https://images.unsplash.com/photo-1541783245831-57d6fb0926d3?w=900"),
            ("Banane caramélisée","Banane poêlée et caramélisée.","Desserts",1800,"https://images.unsplash.com/photo-1488477181946-6428a0291777?w=900"),
            ("Salade de mangue","Mangue fraîche découpée, selon saison.","Desserts",1500,"https://images.unsplash.com/photo-1553279768-865429fa0078?w=900"),
        ]
        existing_names = set(db.scalars(select(Product.name)).all())
        for name, description, category, price, image_url in menu_items:
            if name not in existing_names:
                db.add(Product(name=name, description=description, category=category,
                               price=price, image_url=image_url, available=True))
        # Retirer les anciens exemples de la première maquette.
        for old in db.scalars(select(Product).where(Product.name.in_(
            ["Dibi mouton", "Poulet braisé", "Yassa poulet", "Brochettes", "Thiéboudienne"]
        ))).all():
            db.delete(old)

        if db.scalar(select(func.count(RestaurantTable.id))) == 0:
            db.add_all([RestaurantTable(number=i) for i in range(1, 16)])
        db.commit()
    finally: db.close()

@app.get("/api/health")
def health(): return {"status":"ok", "service":"Chez Ketchup API"}

@app.get("/api/products")
def list_products(category: str | None = None, db: Session = Depends(get_db)):
    query = select(Product).where(Product.available == True)
    if category: query = query.where(Product.category == category)
    products = db.scalars(query.order_by(Product.category, Product.name)).all()
    return [product_out(p) for p in products]

def product_out(p):
    return {"id":p.id,"name":p.name,"description":p.description,"category":p.category,"price":p.price,"image_url":p.image_url,"available":p.available}

@app.post("/api/orders", status_code=201)
def create_order(payload: OrderCreate, db: Session = Depends(get_db)):
    if payload.order_type not in {"sur_place", "a_emporter", "livraison"}:
        raise HTTPException(400, "Type de commande invalide")
    order = Order(customer_name=payload.customer_name or "Client", phone=payload.phone, table_number=payload.table_number,
                  order_type=payload.order_type, notes=payload.notes, total=0, payment_method=payload.payment_method)
    total = 0
    for item in payload.items:
        product = db.get(Product, item.product_id)
        if not product or not product.available: raise HTTPException(400, f"Produit indisponible : {item.product_id}")
        total += product.price * item.quantity
        order.items.append(OrderItem(product_id=product.id, product_name=product.name, quantity=item.quantity, unit_price=product.price))
    order.total = total
    db.add(order); db.commit(); db.refresh(order)
    return order_out(order)

def order_out(o):
    return {"id":o.id,"receipt_number":f"CK-{o.id:06d}","customer_name":o.customer_name,"phone":o.phone,"table_number":o.table_number,"order_type":o.order_type,"notes":o.notes,"total":o.total,"status":o.status,"payment_method":o.payment_method,"payment_status":o.payment_status,"created_at":o.created_at.isoformat(),"items":[{"product_name":i.product_name,"quantity":i.quantity,"unit_price":i.unit_price} for i in o.items]}

@app.post("/api/reservations", status_code=201)
def create_reservation(payload: ReservationCreate, db: Session = Depends(get_db)):
    reservation = Reservation(**payload.model_dump())
    db.add(reservation); db.commit(); db.refresh(reservation)
    return {"message":"Demande de réservation reçue. Le restaurant doit la confirmer.","id":reservation.id}

@app.post("/api/admin/login")
def admin_login(data: dict):
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_PASSWORD", "ChangeMe123!")
    if data.get("username") != username or data.get("password") != password:
        raise HTTPException(401, "Identifiants incorrects")
    return {"access_token":create_token(username),"token_type":"bearer"}

@app.get("/api/admin/summary")
def admin_summary(_: str = Depends(require_admin), db: Session = Depends(get_db)):
    orders = db.scalars(select(Order).order_by(Order.created_at.desc()).limit(100)).all()
    revenue = db.scalar(select(func.coalesce(func.sum(Order.total), 0)).where(Order.payment_status == "paye")) or 0
    return {"orders_count":db.scalar(select(func.count(Order.id))) or 0,"pending_count":db.scalar(select(func.count(Order.id)).where(Order.status=="en_attente")) or 0,"confirmed_revenue":revenue,"products":[product_out(p) for p in db.scalars(select(Product).order_by(Product.category,Product.name)).all()],"orders":[order_out(o) for o in orders]}

@app.post("/api/admin/products", status_code=201)
def add_product(payload: ProductCreate, _: str = Depends(require_admin), db: Session = Depends(get_db)):
    p=Product(**payload.model_dump()); db.add(p); db.commit(); db.refresh(p); return product_out(p)

@app.patch("/api/admin/products/{product_id}")
def update_product(product_id:int, payload:ProductCreate, _:str=Depends(require_admin), db:Session=Depends(get_db)):
    p=db.get(Product,product_id)
    if not p: raise HTTPException(404,"Produit introuvable")
    for k,v in payload.model_dump().items(): setattr(p,k,v)
    db.commit(); db.refresh(p); return product_out(p)

@app.patch("/api/admin/orders/{order_id}/status")
def update_order_status(order_id:int, payload:StatusUpdate, _:str=Depends(require_admin), db:Session=Depends(get_db)):
    allowed={"en_attente","acceptee","en_preparation","prete","servie","annulee"}
    if payload.status not in allowed: raise HTTPException(400,"Statut invalide")
    order=db.get(Order,order_id)
    if not order: raise HTTPException(404,"Commande introuvable")
    order.status=payload.status; db.commit(); return order_out(order)

@app.patch("/api/admin/orders/{order_id}/payment")
def update_payment_status(order_id:int, payload:PaymentStatusUpdate, _:str=Depends(require_admin), db:Session=Depends(get_db)):
    allowed={"non_paye","a_verifier","paye","echec","rembourse"}
    if payload.payment_status not in allowed: raise HTTPException(400,"Statut de paiement invalide")
    order=db.get(Order,order_id)
    if not order: raise HTTPException(404,"Commande introuvable")
    previous_status = order.payment_status
    order.payment_status=payload.payment_status
    db.commit(); db.refresh(order)
    delivery_result = None
    # Envoi automatique uniquement lors de la première transition vers "paye".
    if payload.payment_status == "paye" and previous_status != "paye":
        delivery_result = send_receipt_document(order, db, retry=False)
    result = order_out(order)
    if delivery_result:
        result["whatsapp_receipt"] = delivery_result
    return result

@app.get("/api/admin/orders/{order_id}/receipt-link")
def admin_receipt_link(order_id:int, _:str=Depends(require_admin), db:Session=Depends(get_db)):
    order=db.get(Order,order_id)
    if not order: raise HTTPException(404,"Commande introuvable")
    if order.payment_status != "paye": raise HTTPException(409,"Le reçu est disponible après validation du paiement")
    token=receipt_signature(order.id)
    base=os.getenv("PUBLIC_BASE_URL","https://chez-ketchup-dakar.onrender.com").rstrip("/")
    url=f"{base}/api/receipts/{order.id}.pdf?token={token}"
    return {"receipt_number":f"CK-{order.id:06d}","url":url,"whatsapp":f"https://wa.me/{''.join(c for c in order.phone if c.isdigit())}?text="+__import__('urllib.parse').parse.quote(f"Bonjour {order.customer_name}, voici votre reçu Chez Ketchup : {url}")}



def normalize_whatsapp_phone(raw_phone: str) -> str:
    digits = "".join(c for c in (raw_phone or "") if c.isdigit())
    if digits.startswith("00"):
        digits = digits[2:]
    if len(digits) == 9:
        digits = "221" + digits
    if not digits.startswith("221") or len(digits) != 12:
        raise HTTPException(400, "Numéro WhatsApp invalide. Saisissez le numéro sénégalais avec ou sans +221.")
    return digits


def send_receipt_document(order: Order, db: Session, retry: bool = False):
    """Envoi d'un modèle WhatsApp Utility avec reçu PDF en en-tête document.

    Le modèle doit être approuvé dans WhatsApp Manager avec un HEADER DOCUMENT
    et les variables BODY {{1}} nom, {{2}} numéro reçu, {{3}} montant.
    """
    access_token = os.getenv("WHATSAPP_ACCESS_TOKEN", "").strip()
    phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip()
    api_version = os.getenv("WHATSAPP_API_VERSION", "v27.0").strip()
    template_name = os.getenv("WHATSAPP_RECEIPT_TEMPLATE", "chez_ketchup_receipt").strip()
    template_language = os.getenv("WHATSAPP_RECEIPT_LANGUAGE", "fr").strip()
    if not access_token or not phone_number_id:
        return {"status": "not_configured", "detail": "Cloud API non configurée dans Render."}
    if not os.getenv("PUBLIC_BASE_URL", "").startswith("https://"):
        return {"status": "failed", "detail": "PUBLIC_BASE_URL doit être une URL HTTPS publique."}

    delivery = db.scalar(select(WhatsAppReceiptDelivery).where(WhatsAppReceiptDelivery.order_id == order.id))
    if delivery and delivery.status in {"sent", "delivered", "read"} and not retry:
        return {"status": delivery.status, "message_id": delivery.message_id}
    if not delivery:
        delivery = WhatsAppReceiptDelivery(order_id=order.id, status="pending")
        db.add(delivery); db.commit(); db.refresh(delivery)

    try:
        recipient = normalize_whatsapp_phone(order.phone)
        receipt_token = receipt_signature(order.id)
        base = os.getenv("PUBLIC_BASE_URL").rstrip("/")
        pdf_url = f"{base}/api/receipts/{order.id}.pdf?token={receipt_token}"
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": recipient,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": template_language},
                "components": [
                    {"type": "header", "parameters": [{"type": "document", "document": {
                        "link": pdf_url,
                        "filename": f"Recu_Chez_Ketchup_CK-{order.id:06d}.pdf"
                    }}]},
                    {"type": "body", "parameters": [
                        {"type": "text", "text": order.customer_name or "Client"},
                        {"type": "text", "text": f"CK-{order.id:06d}"},
                        {"type": "text", "text": f"{order.total:,}".replace(",", " ") + " FCFA"}
                    ]}
                ]
            }
        }
        request = urllib.request.Request(
            f"https://graph.facebook.com/{api_version}/{phone_number_id}/messages",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(request, timeout=25) as response:
            result = json.loads(response.read().decode("utf-8"))
        message_id = (result.get("messages") or [{}])[0].get("id")
        delivery.status = "sent"; delivery.message_id = message_id; delivery.error = None
        db.commit()
        return {"status": "sent", "message_id": message_id}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:1200]
        delivery.status = "failed"; delivery.error = detail; db.commit()
        return {"status": "failed", "detail": detail}
    except Exception as exc:
        delivery.status = "failed"; delivery.error = str(exc)[:1200]; db.commit()
        return {"status": "failed", "detail": str(exc)[:500]}


@app.post("/api/admin/orders/{order_id}/send-receipt-whatsapp")
def retry_receipt_whatsapp(order_id: int, _: str = Depends(require_admin), db: Session = Depends(get_db)):
    """Relance manuelle uniquement si l'envoi automatique a échoué."""
    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(404, "Commande introuvable")
    if order.payment_status != "paye":
        raise HTTPException(409, "Validez d'abord le paiement")
    result = send_receipt_document(order, db, retry=True)
    if result.get("status") == "failed":
        raise HTTPException(502, result.get("detail", "Échec de l'envoi WhatsApp"))
    return {"message": "Envoi WhatsApp traité.", **result}


@app.get("/webhooks/whatsapp")
def verify_whatsapp_webhook(hub_mode: str = Query(default=None, alias="hub.mode"), hub_verify_token: str = Query(default=None, alias="hub.verify_token"), hub_challenge: str = Query(default=None, alias="hub.challenge")):
    expected = os.getenv("WHATSAPP_WEBHOOK_VERIFY_TOKEN", "")
    if hub_mode == "subscribe" and expected and hmac.compare_digest(hub_verify_token or "", expected):
        from fastapi.responses import PlainTextResponse
        return PlainTextResponse(hub_challenge or "")
    raise HTTPException(403, "Vérification webhook refusée")


@app.post("/webhooks/whatsapp")
async def whatsapp_webhook(payload: dict):
    # Meta reçoit les statuts sent/delivered/read/failed. On journalise la réception;
    # le suivi détaillé peut être relié au message_id dans une évolution ultérieure.
    return {"received": True}


def receipt_signature(order_id:int):
    secret=os.getenv("SECRET_KEY","dev-only-change-me").encode()
    return hmac.new(secret,str(order_id).encode(),hashlib.sha256).hexdigest()

def valid_receipt_token(order_id:int, token:str):
    return hmac.compare_digest(receipt_signature(order_id),token or "")

@app.get("/api/receipts/{order_id}.pdf")
def public_receipt_pdf(order_id:int, token:str, db:Session=Depends(get_db)):
    order=db.get(Order,order_id)
    if not order or order.payment_status != "paye" or not valid_receipt_token(order_id,token):
        raise HTTPException(404,"Reçu introuvable ou paiement non confirmé")
    buf=io.BytesIO(); pdf=canvas.Canvas(buf,pagesize=A4); width,height=A4
    pdf.setTitle(f"Reçu Chez Ketchup CK-{order.id:06d}")
    pdf.setFillColorRGB(.08,.08,.07); pdf.rect(0,height-125,width,125,fill=1,stroke=0)
    pdf.setFillColorRGB(.84,.68,.38); pdf.setFont("Helvetica-Bold",22); pdf.drawString(48,height-58,"CHEZ KETCHUP")
    pdf.setFillColorRGB(1,1,1); pdf.setFont("Helvetica",10); pdf.drawString(48,height-82,"BOUCHERIE & RESTAURANT — DAKAR")
    y=height-165; pdf.setFillColorRGB(.12,.12,.11); pdf.setFont("Helvetica-Bold",18); pdf.drawString(48,y,"REÇU DE COMMANDE")
    y-=34; pdf.setFont("Helvetica",11); pdf.drawString(48,y,f"N° reçu : CK-{order.id:06d}"); y-=20
    pdf.drawString(48,y,f"Date : {order.created_at.strftime('%d/%m/%Y %H:%M')}"); y-=20
    pdf.drawString(48,y,f"Client : {order.customer_name}"); y-=20
    pdf.drawString(48,y,f"Type : {order.order_type.replace('_',' ')}"); y-=32
    pdf.setFont("Helvetica-Bold",10); pdf.drawString(48,y,"ARTICLE"); pdf.drawRightString(width-48,y,"TOTAL")
    y-=12; pdf.line(48,y,width-48,y); y-=22; pdf.setFont("Helvetica",10)
    for item in order.items:
        pdf.drawString(48,y,f"{item.quantity} x {item.product_name}")
        pdf.drawRightString(width-48,y,f"{item.quantity*item.unit_price:,} FCFA".replace(',',' ')); y-=22
    y-=10; pdf.line(48,y,width-48,y); y-=30
    pdf.setFont("Helvetica-Bold",14); pdf.drawString(48,y,"TOTAL PAYÉ")
    pdf.drawRightString(width-48,y,f"{order.total:,} FCFA".replace(',',' ')); y-=28
    pdf.setFillColorRGB(.12,.48,.27); pdf.setFont("Helvetica-Bold",11); pdf.drawString(48,y,"PAIEMENT VALIDÉ")
    pdf.setFillColorRGB(.35,.35,.35); pdf.setFont("Helvetica",9); pdf.drawString(48,55,"Merci pour votre confiance. Chez Ketchup — Ouest Foire, Dakar.")
    receipt_url=f"{os.getenv('PUBLIC_BASE_URL','https://chez-ketchup-dakar.onrender.com').rstrip('/')}/api/receipts/{order.id}.pdf?token={token}"
    qr_img=qrcode.make(receipt_url); qr_buf=io.BytesIO(); qr_img.save(qr_buf,format="PNG"); qr_buf.seek(0)
    from reportlab.lib.utils import ImageReader
    pdf.drawImage(ImageReader(qr_buf),width-145,65,width=90,height=90,mask='auto')
    pdf.save(); buf.seek(0)
    return StreamingResponse(buf,media_type="application/pdf",headers={"Content-Disposition":f"inline; filename=CK-{order.id:06d}.pdf"})

@app.get("/api/admin/reservations")
def list_reservations(_:str=Depends(require_admin), db:Session=Depends(get_db)):
    rows=db.scalars(select(Reservation).order_by(Reservation.created_at.desc())).all()
    return [{"id":r.id,"customer_name":r.customer_name,"phone":r.phone,"reservation_date":r.reservation_date,"guests":r.guests,"notes":r.notes,"status":r.status,"created_at":r.created_at.isoformat()} for r in rows]

@app.patch("/api/admin/reservations/{reservation_id}/status")
def update_reservation_status(reservation_id:int, payload:StatusUpdate, _:str=Depends(require_admin), db:Session=Depends(get_db)):
    allowed={"a_confirmer","confirmee","refusee","annulee"}
    if payload.status not in allowed: raise HTTPException(400,"Statut de réservation invalide")
    reservation=db.get(Reservation,reservation_id)
    if not reservation: raise HTTPException(404,"Réservation introuvable")
    reservation.status=payload.status; db.commit(); db.refresh(reservation)
    return {"id":reservation.id,"status":reservation.status}

@app.delete("/api/admin/products/{product_id}")
def delete_product(product_id:int, _:str=Depends(require_admin), db:Session=Depends(get_db)):
    product=db.get(Product,product_id)
    if not product: raise HTTPException(404,"Produit introuvable")
    product.available=False; db.commit()
    return {"message":"Produit désactivé"}

@app.get("/api/tables/{number}/qr")
def table_qr(number:int, _:str=Depends(require_admin)):
    base=os.getenv("PUBLIC_BASE_URL","http://127.0.0.1:8000").rstrip("/")
    img=qrcode.make(f"{base}/?table={number}")
    buf=io.BytesIO(); img.save(buf,format="PNG"); buf.seek(0)
    return StreamingResponse(buf,media_type="image/png",headers={"Content-Disposition":f"inline; filename=table-{number}.png"})
