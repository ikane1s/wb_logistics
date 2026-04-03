import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import SessionLocal  # noqa: E402
from backend.models import Warehouse, WarehouseLocation  # noqa: E402


warehouses = [
    (1, "Коледино", WarehouseLocation.KOLEDINO),
    (2, "Подольск", WarehouseLocation.PODOLSK),
]
db = SessionLocal()
for wb_id, name, loc in warehouses:
    if not db.query(Warehouse).filter(Warehouse.wb_warehouse_id == wb_id).first():
        db.add(Warehouse(wb_warehouse_id=wb_id, name=name, location=loc))
db.commit()
db.close()
