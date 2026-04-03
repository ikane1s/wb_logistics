from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import ProductSizeVariant, SizeDimension
from backend.schemas import SizeAdd
from backend.services.size_balance_manager import SizeAwareBalanceManager


router = APIRouter()


@router.get("/products/{nm_id}/sizes")
async def get_product_sizes(nm_id: int, db: Session = Depends(get_db)):
    manager = SizeAwareBalanceManager(db)
    return manager.get_size_breakdown(nm_id)


@router.get("/products/{nm_id}/sizes/performance")
async def get_size_performance(nm_id: int, db: Session = Depends(get_db)):
    manager = SizeAwareBalanceManager(db)
    return manager.get_size_performance_report(nm_id)


@router.get("/products/{nm_id}/sizes/{size_id}/balance")
async def get_size_balance(
    nm_id: int, size_id: int, warehouse_id: int = None, db: Session = Depends(get_db)
):
    variant = (
        db.query(ProductSizeVariant)
        .filter(
            ProductSizeVariant.product_nm_id == nm_id,
            ProductSizeVariant.size_id == size_id,
        )
        .first()
    )
    if not variant:
        raise HTTPException(status_code=404, detail="Size variant not found")
    manager = SizeAwareBalanceManager(db)
    balance = manager._get_or_create_balance(variant.id, warehouse_id)
    return {
        "size_name": variant.size.size_name,
        "sku_id": variant.sku_id,
        "price": variant.price,
        "balances": {
            "in_supply": balance.quantity_in_supply,
            "in_warehouse": balance.quantity_in_warehouse,
            "reserved": balance.quantity_reserved,
            "shipped": balance.quantity_shipped,
            "at_pvz": balance.quantity_at_pvz,
            "picked_up": balance.quantity_picked_up,
            "returned": balance.quantity_returned,
            "damaged": balance.quantity_damaged,
            "available": balance.available_to_sell,
        },
    }


@router.post("/products/{nm_id}/sizes")
async def add_size(nm_id: int, data: SizeAdd, db: Session = Depends(get_db)):
    size = db.query(SizeDimension).filter(SizeDimension.size_code == data.size_code).first()
    if not size:
        raise HTTPException(status_code=404, detail="Size code not found")
    existing = (
        db.query(ProductSizeVariant)
        .filter(
            ProductSizeVariant.product_nm_id == nm_id,
            ProductSizeVariant.size_id == size.id,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Size already exists for this product")

    variant = ProductSizeVariant(
        product_nm_id=nm_id,
        size_id=size.id,
        sku_id=f"{nm_id}_{data.size_code}",
        price=data.price,
        cost_price=data.cost_price,
    )
    db.add(variant)
    db.commit()
    db.refresh(variant)
    return variant
