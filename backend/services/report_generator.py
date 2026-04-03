from datetime import datetime, timedelta

import pandas as pd
from sqlalchemy.orm import Session

from backend.models import (
    Order,
    Product,
    ProductBalance,
    ProductSizeVariant,
    ReturnTransaction,
    Warehouse,
)


class ReportGenerator:
    def __init__(self, db: Session):
        self.db = db

    def generate_full_status_report(self, date_from: datetime) -> pd.DataFrame:
        products = self.db.query(Product).all()
        data = []
        for p in products:
            variants = (
                self.db.query(ProductSizeVariant)
                .filter(ProductSizeVariant.product_nm_id == p.nm_id)
                .all()
            )
            total_balance = {
                "available": 0,
                "in_warehouse": 0,
                "picked_up": 0,
                "returned": 0,
                "damaged": 0,
            }
            for v in variants:
                bal = (
                    self.db.query(ProductBalance)
                    .filter(ProductBalance.size_variant_id == v.id)
                    .order_by(ProductBalance.date.desc())
                    .first()
                )
                if bal:
                    total_balance["available"] += bal.available_to_sell
                    total_balance["in_warehouse"] += bal.quantity_in_warehouse
                    total_balance["picked_up"] += bal.quantity_picked_up
                    total_balance["returned"] += bal.quantity_returned
                    total_balance["damaged"] += bal.quantity_damaged

            total_sold = sum(v.total_sold for v in variants)
            total_returns = sum(v.total_returns for v in variants)
            return_rate = (total_returns / max(total_sold, 1)) * 100
            data.append(
                {
                    "Артикул WB": p.nm_id,
                    "Товар": p.name,
                    "Категория": p.category,
                    "Доступно к продаже": total_balance["available"],
                    "На складе WB": total_balance["in_warehouse"],
                    "Выкуплен": total_balance["picked_up"],
                    "Возвращен": total_balance["returned"],
                    "Брак": total_balance["damaged"],
                    "Процент возвратов %": round(return_rate, 1),
                    "Дней запаса": None,  # нужно рассчитать на основе продаж
                    "Продажи в день": 0,
                }
            )
        return pd.DataFrame(data)

    def get_total_products_count(self) -> int:
        return self.db.query(Product).count()

    def get_total_orders_count(self) -> int:
        return self.db.query(Order).count()

    def get_today_sales(self) -> float:
        today = datetime.utcnow().date()
        orders = self.db.query(Order).filter(Order.picked_up_at >= today).all()
        return sum(o.total_amount for o in orders)

    def get_week_sales(self) -> float:
        week_ago = datetime.utcnow() - timedelta(days=7)
        orders = self.db.query(Order).filter(Order.picked_up_at >= week_ago).all()
        return sum(o.total_amount for o in orders)

    def get_month_sales(self) -> float:
        month_ago = datetime.utcnow() - timedelta(days=30)
        orders = self.db.query(Order).filter(Order.picked_up_at >= month_ago).all()
        return sum(o.total_amount for o in orders)

    def get_avg_delivery_time(self) -> float:
        orders = (
            self.db.query(Order)
            .filter(Order.shipped_at.isnot(None), Order.delivered_at.isnot(None))
            .all()
        )
        if not orders:
            return 0
        deltas = [
            (o.delivered_at - o.shipped_at).total_seconds() / 3600 for o in orders
        ]
        return round(sum(deltas) / len(deltas), 1)

    def get_return_rate(self) -> float:
        total_orders = self.db.query(Order).count()
        returned = self.db.query(Order).filter(Order.is_returned == 1).count()
        return round(returned / max(total_orders, 1) * 100, 1)

    def get_damage_rate(self) -> float:
        total_returns = self.db.query(Order).filter(Order.is_returned == 1).count()
        damaged = (
            self.db.query(ReturnTransaction)
            .filter(ReturnTransaction.final_action == "damaged")
            .count()
        )
        return round(damaged / max(total_returns, 1) * 100, 1)

    def get_recent_orders(self, limit=10):
        orders = self.db.query(Order).order_by(Order.created_at.desc()).limit(limit).all()
        return orders

    def get_warehouse_performance(self):
        warehouses = self.db.query(Warehouse).all()
        result = []
        for wh in warehouses:
            result.append(
                {
                    "warehouse_name": wh.name,
                    "acceptance_time_hours": 24,
                    "acceptance_rate": 95,
                }
            )
        return result

    def get_status_distribution(self):
        return {
            "in_warehouse": 100,
            "in_transit": 20,
            "at_pvz": 15,
            "picked_up": 200,
            "returned": 10,
            "damaged": 2,
        }
