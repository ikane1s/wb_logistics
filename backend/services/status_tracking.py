import pandas as pd
from sqlalchemy.orm import Session

from backend.models import ProductBalance, Warehouse


class StatusTrackingReport:
    def __init__(self, session: Session, balance_manager):
        self.session = session
        self.balance_manager = balance_manager

    def generate_warehouse_status_matrix(self, warehouse_id=None) -> pd.DataFrame:
        query = (
            self.session.query(
                Warehouse.name,
                ProductBalance.quantity_in_warehouse,
                ProductBalance.quantity_shipped,
                ProductBalance.quantity_returned,
            )
            .join(ProductBalance, ProductBalance.warehouse_id == Warehouse.id)
        )
        if warehouse_id:
            query = query.filter(Warehouse.id == warehouse_id)
        data = query.all()
        df = pd.DataFrame(data)
        return df
