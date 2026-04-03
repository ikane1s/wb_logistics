import logging
from datetime import datetime
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from backend.models import (
    BalanceHistory,
    Order,
    OrderStatus,
    ProductBalance,
    ProductSizeVariant,
    ReturnReason,
    ReturnTransaction,
    StockStatus,
)


logger = logging.getLogger(__name__)


class SizeAwareBalanceManager:
    def __init__(self, session: Session):
        self.session = session

    def update_size_balance(
        self,
        size_variant_id: int,
        from_status: StockStatus,
        to_status: StockStatus,
        quantity: int,
        order_id: Optional[int] = None,
        supply_id: Optional[int] = None,
        warehouse_id: Optional[int] = None,
        source: str = "system",
    ) -> bool:
        try:
            balance = self._get_or_create_balance(size_variant_id, warehouse_id)
            current = self._get_quantity_by_status(balance, from_status)
            if current < quantity:
                logger.error(
                    f"Not enough stock for variant {size_variant_id} in {from_status}"
                )
                return False

            self._decrease_balance(balance, from_status, quantity)
            self._increase_balance(balance, to_status, quantity)
            balance.available_to_sell = self._calculate_available_to_sell(balance)
            balance.last_sync_at = datetime.utcnow()

            history = BalanceHistory(
                product_nm_id=balance.product_nm_id,
                size_variant_id=size_variant_id,
                status_from=from_status,
                status_to=to_status,
                quantity_change=quantity,
                order_id=order_id,
                supply_id=supply_id,
                previous_balance=current,
                new_balance=current - quantity,
                source=source,
            )
            self.session.add(history)
            self.session.commit()
            return True
        except Exception as e:
            self.session.rollback()
            logger.error(str(e))
            return False

    def process_order_flow(self, order: Order) -> dict:
        changes = {"transitions": []}
        try:
            self._get_or_create_balance(order.size_variant_id, order.from_warehouse_id)

            if order.status == OrderStatus.NEW:
                self.update_size_balance(
                    order.size_variant_id,
                    StockStatus.IN_WAREHOUSE,
                    StockStatus.RESERVED,
                    order.quantity,
                    order_id=order.id,
                )
                order.current_balance_status = StockStatus.RESERVED
                changes["transitions"].append(
                    {"from": "IN_WAREHOUSE", "to": "RESERVED", "quantity": order.quantity}
                )
            elif order.status == OrderStatus.SHIPPED:
                self.update_size_balance(
                    order.size_variant_id,
                    StockStatus.RESERVED,
                    StockStatus.SHIPPED_TO_CUSTOMER,
                    order.quantity,
                    order_id=order.id,
                )
                order.current_balance_status = StockStatus.SHIPPED_TO_CUSTOMER
            elif order.status == OrderStatus.DELIVERED:
                self.update_size_balance(
                    order.size_variant_id,
                    StockStatus.AT_PVZ,
                    StockStatus.PICKED_UP,
                    order.quantity,
                    order_id=order.id,
                )
                order.current_balance_status = StockStatus.PICKED_UP
                order.is_successful = 1
                order.picked_up_at = datetime.utcnow()

                variant = self.session.query(ProductSizeVariant).get(order.size_variant_id)
                if variant:
                    variant.total_sold += order.quantity
                    variant.return_rate = (
                        variant.total_returns / max(variant.total_sold, 1)
                    ) * 100

            self.session.commit()
            return changes
        except Exception as e:
            self.session.rollback()
            return {"error": str(e)}

    def process_return(
        self,
        order: Order,
        reason: ReturnReason,
        quantity: int = None,
        is_damaged: bool = False,
    ) -> bool:
        quantity = quantity or order.quantity
        try:
            if is_damaged:
                success = self.update_size_balance(
                    order.size_variant_id,
                    StockStatus.PICKED_UP,
                    StockStatus.DAMAGED,
                    quantity,
                    order_id=order.id,
                    source="return",
                )
            else:
                success = self.update_size_balance(
                    order.size_variant_id,
                    StockStatus.PICKED_UP,
                    StockStatus.IN_RETURN_TRANSIT,
                    quantity,
                    order_id=order.id,
                    source="return",
                )

            if success:
                order.is_returned = 1
                order.return_reason = reason
                order.returned_at = datetime.utcnow()

                variant = self.session.query(ProductSizeVariant).get(order.size_variant_id)
                if variant:
                    variant.total_returns += quantity
                    variant.return_rate = (
                        variant.total_returns / max(variant.total_sold, 1)
                    ) * 100

                return_txn = ReturnTransaction(
                    return_id=f"RET-{order.order_id}-{int(datetime.utcnow().timestamp())}",
                    order_id=order.id,
                    product_nm_id=order.product_nm_id,
                    size_variant_id=order.size_variant_id,
                    quantity=quantity,
                    reason=reason,
                    status="initiated",
                )
                self.session.add(return_txn)
                self.session.commit()
                return True

            return False
        except Exception as e:
            self.session.rollback()
            logger.error(str(e))
            return False

    def get_size_breakdown(self, product_nm_id: int) -> Dict:
        result = {
            "product_nm_id": product_nm_id,
            "sizes": [],
            "total_metrics": {"total_available": 0},
        }
        variants = (
            self.session.query(ProductSizeVariant)
            .filter(ProductSizeVariant.product_nm_id == product_nm_id)
            .all()
        )
        for v in variants:
            balance = (
                self.session.query(ProductBalance)
                .filter(ProductBalance.size_variant_id == v.id)
                .order_by(ProductBalance.date.desc())
                .first()
            )
            if balance:
                result["sizes"].append(
                    {
                        "size_name": v.size.size_name,
                        "size_code": v.size.size_code,
                        "sku_id": v.sku_id,
                        "price": v.price,
                        "balances": {
                            "in_warehouse": balance.quantity_in_warehouse,
                            "available_to_sell": balance.available_to_sell,
                            "picked_up": balance.quantity_picked_up,
                            "returned": balance.quantity_returned,
                            "damaged": balance.quantity_damaged,
                        },
                    }
                )
                result["total_metrics"]["total_available"] += balance.available_to_sell
        return result

    def get_size_performance_report(self, product_nm_id: int) -> List[Dict]:
        variants = (
            self.session.query(ProductSizeVariant)
            .filter(ProductSizeVariant.product_nm_id == product_nm_id)
            .all()
        )
        report = []
        for v in variants:
            balance = (
                self.session.query(ProductBalance)
                .filter(ProductBalance.size_variant_id == v.id)
                .order_by(ProductBalance.date.desc())
                .first()
            )
            days_active = (datetime.utcnow() - v.created_at).days or 1
            sales_per_day = v.total_sold / days_active
            stock = balance.available_to_sell if balance else 0
            days_of_stock = stock / sales_per_day if sales_per_day > 0 else float("inf")

            report.append(
                {
                    "size_name": v.size.size_name,
                    "sku_id": v.sku_id,
                    "price": v.price,
                    "total_sold": v.total_sold,
                    "total_returns": v.total_returns,
                    "return_rate": round(v.return_rate, 1),
                    "current_stock": stock,
                    "sales_per_day": round(sales_per_day, 2),
                    "days_of_stock": round(days_of_stock, 1)
                    if days_of_stock != float("inf")
                    else "∞",
                    "is_best_seller": v.total_sold
                    == max([vv.total_sold for vv in variants], default=0),
                    "is_problematic": v.return_rate > 15,
                }
            )

        report.sort(key=lambda x: x["total_sold"], reverse=True)
        return report

    def _get_or_create_balance(
        self, size_variant_id: int, warehouse_id: Optional[int] = None
    ) -> ProductBalance:
        variant = self.session.query(ProductSizeVariant).get(size_variant_id)
        balance = (
            self.session.query(ProductBalance)
            .filter(
                ProductBalance.size_variant_id == size_variant_id,
                ProductBalance.warehouse_id == warehouse_id,
            )
            .order_by(ProductBalance.date.desc())
            .first()
        )
        if not balance:
            balance = ProductBalance(
                product_nm_id=variant.product_nm_id,
                size_variant_id=size_variant_id,
                warehouse_id=warehouse_id,
            )
            self.session.add(balance)
            self.session.flush()
        return balance

    def _get_quantity_by_status(self, balance: ProductBalance, status: StockStatus) -> int:
        mapping = {
            StockStatus.IN_SUPPLY: balance.quantity_in_supply,
            StockStatus.IN_WAREHOUSE: balance.quantity_in_warehouse,
            StockStatus.IN_SELLER_WAREHOUSE: balance.quantity_in_seller_warehouse,
            StockStatus.RESERVED: balance.quantity_reserved,
            StockStatus.SHIPPED_TO_CUSTOMER: balance.quantity_shipped,
            StockStatus.AT_PVZ: balance.quantity_at_pvz,
            StockStatus.PICKED_UP: balance.quantity_picked_up,
            StockStatus.IN_RETURN_TRANSIT: balance.quantity_in_return_transit,
            StockStatus.RETURNED: balance.quantity_returned,
            StockStatus.DAMAGED: balance.quantity_damaged,
        }
        return mapping.get(status, 0)

    def _increase_balance(self, balance: ProductBalance, status: StockStatus, qty: int):
        if status == StockStatus.IN_SUPPLY:
            balance.quantity_in_supply += qty
            balance.total_incoming += qty
        elif status == StockStatus.IN_WAREHOUSE:
            balance.quantity_in_warehouse += qty
            balance.total_incoming += qty
        elif status == StockStatus.RESERVED:
            balance.quantity_reserved += qty
        elif status == StockStatus.SHIPPED_TO_CUSTOMER:
            balance.quantity_shipped += qty
            balance.total_outgoing += qty
        elif status == StockStatus.AT_PVZ:
            balance.quantity_at_pvz += qty
        elif status == StockStatus.PICKED_UP:
            balance.quantity_picked_up += qty
        elif status == StockStatus.IN_RETURN_TRANSIT:
            balance.quantity_in_return_transit += qty
        elif status == StockStatus.RETURNED:
            balance.quantity_returned += qty
            balance.total_incoming += qty
        elif status == StockStatus.DAMAGED:
            balance.quantity_damaged += qty

    def _decrease_balance(self, balance: ProductBalance, status: StockStatus, qty: int):
        if status == StockStatus.IN_SUPPLY:
            balance.quantity_in_supply -= qty
        elif status == StockStatus.IN_WAREHOUSE:
            balance.quantity_in_warehouse -= qty
        elif status == StockStatus.RESERVED:
            balance.quantity_reserved -= qty
        elif status == StockStatus.SHIPPED_TO_CUSTOMER:
            balance.quantity_shipped -= qty
        elif status == StockStatus.AT_PVZ:
            balance.quantity_at_pvz -= qty
        elif status == StockStatus.PICKED_UP:
            balance.quantity_picked_up -= qty
        elif status == StockStatus.IN_RETURN_TRANSIT:
            balance.quantity_in_return_transit -= qty
        elif status == StockStatus.RETURNED:
            balance.quantity_returned -= qty
        elif status == StockStatus.DAMAGED:
            balance.quantity_damaged -= qty

    def _calculate_available_to_sell(self, balance: ProductBalance) -> int:
        return balance.quantity_in_warehouse + balance.quantity_in_supply
