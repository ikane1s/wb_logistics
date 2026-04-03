import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import SessionLocal  # noqa: E402
from backend.models import SizeDimension, SizeType  # noqa: E402


sizes = [
    ("XS", "XS", SizeType.CLOTHING, 1),
    ("S", "S", SizeType.CLOTHING, 2),
    ("M", "M", SizeType.CLOTHING, 3),
    ("L", "L", SizeType.CLOTHING, 4),
    ("XL", "XL", SizeType.CLOTHING, 5),
    ("XXL", "XXL", SizeType.CLOTHING, 6),
    ("35", "35", SizeType.SHOES, 10),
    ("36", "36", SizeType.SHOES, 11),
    ("37", "37", SizeType.SHOES, 12),
    ("38", "38", SizeType.SHOES, 13),
    ("39", "39", SizeType.SHOES, 14),
    ("40", "40", SizeType.SHOES, 15),
]

db = SessionLocal()
for code, name, stype, order in sizes:
    if not db.query(SizeDimension).filter(SizeDimension.size_code == code).first():
        db.add(
            SizeDimension(
                size_code=code, size_name=name, size_type=stype, sort_order=order
            )
        )
db.commit()
db.close()
print("Sizes loaded")
