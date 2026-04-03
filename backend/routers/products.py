from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Product


router = APIRouter()


@router.get("/")
async def list_products(db: Session = Depends(get_db)):
    products = db.query(Product).all()
    return products


@router.get("/{nm_id}")
async def get_product(nm_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.nm_id == nm_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
