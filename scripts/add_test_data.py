import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import SessionLocal  # noqa: E402
from backend.models import (  # noqa: E402
    Product,
    ProductSizeVariant,
    SizeDimension,
    StockStatus,
)
from backend.services.size_balance_manager import SizeAwareBalanceManager  # noqa: E402


db = SessionLocal()
manager = SizeAwareBalanceManager(db)
product = Product(
    nm_id=123456,
    name="Тестовый товар",
    category="Одежда",
    base_price=1990,
    cost_price=800,
    has_sizes=1,
)
db.add(product)
db.commit()

size_m = db.query(SizeDimension).filter(SizeDimension.size_code == "M").first()
if size_m:
    variant = ProductSizeVariant(
        product_nm_id=123456, size_id=size_m.id, sku_id="123456_M", price=1990, cost_price=800
    )
    db.add(variant)
    db.commit()
    manager.update_size_balance(
        variant.id, StockStatus.IN_SUPPLY, StockStatus.IN_WAREHOUSE, 100, source="test"
    )
print("Test data added")
