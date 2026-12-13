from pydantic import BaseModel, Field
from typing import Optional

class ProductCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = ""
    category: str = "Plats"
    price: int = Field(gt=0)
    image_url: str = ""
    available: bool = True

class ItemIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, le=30)

class OrderCreate(BaseModel):
    customer_name: str = "Client"
    phone: str = ""
    table_number: Optional[int] = None
    order_type: str = "sur_place"
    notes: str = ""
    payment_method: str = "a_confirmer"
    items: list[ItemIn] = Field(min_length=1)

class ReservationCreate(BaseModel):
    customer_name: str
    phone: str
    reservation_date: str
    guests: int = Field(gt=0, le=30)
    notes: str = ""

class StatusUpdate(BaseModel):
    status: str

class PaymentStatusUpdate(BaseModel):
    payment_status: str
