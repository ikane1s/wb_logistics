from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ProductBase(BaseModel):
    nm_id: int
    name: str
    category: Optional[str] = None
    base_price: float
    cost_price: Optional[float] = None


class ProductCreate(ProductBase):
    pass


class Product(ProductBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class OrderStatusUpdate(BaseModel):
    status: str


class ReturnRequest(BaseModel):
    reason: str
    quantity: Optional[int] = 1
    is_damaged: bool = False


class SizeAdd(BaseModel):
    size_code: str
    price: float
    cost_price: Optional[float] = None
