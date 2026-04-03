from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Order, OrderStatus, ReturnReason
from backend.schemas import OrderStatusUpdate, ReturnRequest
from backend.services.size_balance_manager import SizeAwareBalanceManager


router = APIRouter()


@router.get("/{order_id}")
async def get_order(order_id: str, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("/{order_id}/status")
async def update_order_status(
    order_id: str, update: OrderStatusUpdate, db: Session = Depends(get_db)
):
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    manager = SizeAwareBalanceManager(db)
    new_status = getattr(OrderStatus, update.status.upper(), None)
    if new_status:
        order.status = new_status
        manager.process_order_flow(order)
        db.commit()
        return {"status": "updated"}

    raise HTTPException(status_code=400, detail="Invalid status")


@router.post("/{order_id}/return")
async def create_return(order_id: str, req: ReturnRequest, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    reason = getattr(ReturnReason, req.reason.upper(), ReturnReason.OTHER)
    manager = SizeAwareBalanceManager(db)
    success = manager.process_return(order, reason, req.quantity, req.is_damaged)
    if not success:
        raise HTTPException(status_code=400, detail="Return processing failed")
    return {"status": "return_created"}
