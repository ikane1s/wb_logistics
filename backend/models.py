from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from backend.database import Base


# === ENUMS ===


class StockStatus(PyEnum):
    IN_SUPPLY = "В поставке"
    IN_WAREHOUSE = "На складе WB"
    IN_SELLER_WAREHOUSE = "На складе селлера"
    RESERVED = "Зарезервирован"
    SHIPPED_TO_CUSTOMER = "Отправлен покупателю"
    AT_PVZ = "Ожидает на ПВЗ"
    PICKED_UP = "Выкуплен"
    IN_RETURN_TRANSIT = "Возвращается на склад"
    RETURNED = "Возвращен"
    DAMAGED = "Брак"
    UTILIZED = "Утилизирован"


class OrderStatus(PyEnum):
    NEW = "Новый"
    ASSEMBLY = "На сборке"
    READY_TO_SHIP = "Готов к отгрузке"
    SHIPPED = "Отгружен"
    TRANSIT_TO_PVZ = "Транзит на ПВЗ"
    DELIVERED = "Доставлен"
    CANCELLED = "Отменен"
    RETURNED = "Возврат"


class SupplyStatus(PyEnum):
    DRAFT = "Черновик"
    CREATED = "Создана"
    ASSEMBLING = "Комплектуется"
    READY = "Готова к отгрузке"
    DELIVERING = "В пути на склад WB"
    ACCEPTING = "На приемке"
    ACCEPTED = "Принята"
    REJECTED = "Отклонена"
    PARTIAL_ACCEPTED = "Частично принята"
    STORED = "На хранении"


class WarehouseLocation(PyEnum):
    KOLEDINO = "Коледино"
    PODOLSK = "Подольск"
    ELEKTROSTAL = "Электросталь"
    SAINT_PETERSBURG = "Санкт-Петербург"
    NOVOSIBIRSK = "Новосибирск"
    EKATERINBURG = "Екатеринбург"
    KAZAN = "Казань"
    KRASNODAR = "Краснодар"


class SizeType(PyEnum):
    CLOTHING = "Одежда"
    SHOES = "Обувь"
    ACCESSORIES = "Аксессуары"
    UNIVERSAL = "Универсальный"


class ReturnReason(PyEnum):
    NOT_FIT = "Не подошел размер/фасон"
    DEFECT = "Брак/дефект"
    NOT_DESCRIBED = "Не соответствует описанию"
    LOGISTICS_DAMAGE = "Поврежден при доставке"
    DIDNT_PICKUP = "Не выкупил (просрочка ПВЗ)"
    OTHER = "Другое"


# === ТАБЛИЦЫ ===


class SizeDimension(Base):
    __tablename__ = "size_dimensions"

    id = Column(Integer, primary_key=True)
    size_code = Column(String(50), nullable=False, unique=True)
    size_name = Column(String(100))
    size_type = Column(Enum(SizeType))
    sort_order = Column(Integer)
    chest_cm = Column(Float, nullable=True)
    waist_cm = Column(Float, nullable=True)
    hip_cm = Column(Float, nullable=True)
    foot_length_cm = Column(Float, nullable=True)
    wb_size_id = Column(String(50), nullable=True)


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True)
    nm_id = Column(Integer, unique=True, nullable=False, index=True)
    name = Column(String(255))
    vendor_code = Column(String(100))
    category = Column(String(100))
    size_type = Column(Enum(SizeType), nullable=True)
    has_sizes = Column(Integer, default=0)
    base_price = Column(Float)
    cost_price = Column(Float)
    weight_kg = Column(Float)
    volume_l = Column(Float)
    dimensions = Column(JSON)
    is_oversized = Column(Integer, default=0)
    shelf_life_days = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    size_variants = relationship(
        "ProductSizeVariant", back_populates="product", cascade="all, delete-orphan"
    )
    balances = relationship("ProductBalance", back_populates="product")


class ProductSizeVariant(Base):
    __tablename__ = "product_size_variants"

    id = Column(Integer, primary_key=True)
    product_nm_id = Column(Integer, ForeignKey("products.nm_id"), nullable=False, index=True)
    size_id = Column(Integer, ForeignKey("size_dimensions.id"), nullable=False)
    sku_id = Column(String(100), unique=True, nullable=False, index=True)
    price = Column(Float)
    cost_price = Column(Float)
    weight_kg = Column(Float, nullable=True)
    volume_l = Column(Float, nullable=True)
    total_sold = Column(Integer, default=0)
    total_returns = Column(Integer, default=0)
    total_damaged = Column(Integer, default=0)
    conversion_rate = Column(Float, default=0.0)
    return_rate = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    product = relationship("Product", back_populates="size_variants")
    size = relationship("SizeDimension")
    balances = relationship("ProductBalance", back_populates="size_variant")
    orders = relationship("Order", back_populates="size_variant")

    __table_args__ = (
        UniqueConstraint("product_nm_id", "size_id", name="uq_product_size"),
        Index("idx_product_size_sku", "sku_id"),
    )


class Warehouse(Base):
    __tablename__ = "warehouses"

    id = Column(Integer, primary_key=True)
    wb_warehouse_id = Column(Integer, unique=True, nullable=False)
    name = Column(String(100))
    location = Column(Enum(WarehouseLocation))
    coverage_region = Column(String(200))
    is_active = Column(Integer, default=1)

    movements = relationship("Movement", back_populates="warehouse")


class Supply(Base):
    __tablename__ = "supplies"

    id = Column(Integer, primary_key=True)
    supply_id = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200))
    supply_type = Column(Enum("FBO", "FBS", name="supply_type"))
    status = Column(Enum(SupplyStatus), default=SupplyStatus.DRAFT)
    created_at = Column(DateTime, default=datetime.utcnow)
    assembled_at = Column(DateTime, nullable=True)
    shipped_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)
    accepted_at = Column(DateTime, nullable=True)
    stored_at = Column(DateTime, nullable=True)
    total_items = Column(Integer)
    accepted_items = Column(Integer)
    rejected_items = Column(Integer)
    missing_items = Column(Integer)
    to_warehouse_id = Column(Integer, ForeignKey("warehouses.id"))

    movements = relationship("Movement", back_populates="supply")
    orders = relationship("Order", back_populates="supply")


class Movement(Base):
    __tablename__ = "movements"

    id = Column(Integer, primary_key=True)
    supply_id = Column(Integer, ForeignKey("supplies.id"), nullable=True, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    meta = Column(JSON, nullable=True)

    supply = relationship("Supply", back_populates="movements")
    warehouse = relationship("Warehouse", back_populates="movements")


class ProductBalance(Base):
    __tablename__ = "product_balances"

    id = Column(Integer, primary_key=True)
    product_nm_id = Column(Integer, ForeignKey("products.nm_id"), nullable=False, index=True)
    size_variant_id = Column(
        Integer, ForeignKey("product_size_variants.id"), nullable=False, index=True
    )
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    date = Column(DateTime, default=datetime.utcnow, index=True)
    quantity_in_supply = Column(Integer, default=0)
    quantity_in_warehouse = Column(Integer, default=0)
    quantity_in_seller_warehouse = Column(Integer, default=0)
    quantity_reserved = Column(Integer, default=0)
    quantity_shipped = Column(Integer, default=0)
    quantity_at_pvz = Column(Integer, default=0)
    quantity_picked_up = Column(Integer, default=0)
    quantity_in_return_transit = Column(Integer, default=0)
    quantity_returned = Column(Integer, default=0)
    quantity_damaged = Column(Integer, default=0)
    quantity_utilized = Column(Integer, default=0)
    total_incoming = Column(Integer, default=0)
    total_outgoing = Column(Integer, default=0)
    available_to_sell = Column(Integer, default=0)
    last_sync_at = Column(DateTime, default=datetime.utcnow)

    product = relationship("Product", back_populates="balances")
    size_variant = relationship("ProductSizeVariant", back_populates="balances")
    warehouse = relationship("Warehouse")

    __table_args__ = (
        Index(
            "idx_product_size_warehouse_date",
            "product_nm_id",
            "size_variant_id",
            "warehouse_id",
            "date",
        ),
    )


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)
    order_id = Column(String(50), unique=True, nullable=False, index=True)
    product_nm_id = Column(Integer, ForeignKey("products.nm_id"))
    size_variant_id = Column(Integer, ForeignKey("product_size_variants.id"), nullable=False)
    supply_id = Column(Integer, ForeignKey("supplies.id"), nullable=True)
    quantity = Column(Integer, default=1)
    price = Column(Float)
    total_amount = Column(Float)
    size_name = Column(String(50))
    size_code = Column(String(50))
    status = Column(Enum(OrderStatus), default=OrderStatus.NEW)
    current_balance_status = Column(Enum(StockStatus))
    created_at = Column(DateTime, default=datetime.utcnow)
    assembled_at = Column(DateTime, nullable=True)
    shipped_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)
    picked_up_at = Column(DateTime, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    returned_at = Column(DateTime, nullable=True)
    return_reason = Column(Enum(ReturnReason), nullable=True)
    from_warehouse_id = Column(Integer, ForeignKey("warehouses.id"))
    pvz_address = Column(String(500))
    is_fbo = Column(Integer, default=0)
    is_successful = Column(Integer, default=0)
    is_returned = Column(Integer, default=0)

    product = relationship("Product")
    size_variant = relationship("ProductSizeVariant", back_populates="orders")
    supply = relationship("Supply", back_populates="orders")

    __table_args__ = (Index("idx_order_size", "size_variant_id"),)


class ReturnTransaction(Base):
    __tablename__ = "return_transactions"

    id = Column(Integer, primary_key=True)
    return_id = Column(String(100), unique=True, nullable=False)
    order_id = Column(Integer, ForeignKey("orders.id"))
    product_nm_id = Column(Integer, ForeignKey("products.nm_id"))
    size_variant_id = Column(Integer, ForeignKey("product_size_variants.id"))
    quantity = Column(Integer, default=1)
    size_name = Column(String(50))
    reason = Column(Enum(ReturnReason))
    reason_details = Column(String(500))
    status = Column(String(50))
    quality_check_status = Column(String(50))
    initiated_at = Column(DateTime, default=datetime.utcnow)
    shipped_at = Column(DateTime, nullable=True)
    received_at = Column(DateTime, nullable=True)
    inspected_at = Column(DateTime, nullable=True)
    processed_at = Column(DateTime, nullable=True)
    refund_amount = Column(Float)
    compensation_amount = Column(Float)
    final_action = Column(String(50))
    is_compensated = Column(Integer, default=0)

    order = relationship("Order")
    size_variant = relationship("ProductSizeVariant")


class BalanceHistory(Base):
    __tablename__ = "balance_history"

    id = Column(Integer, primary_key=True)
    product_nm_id = Column(Integer, ForeignKey("products.nm_id"), index=True)
    size_variant_id = Column(Integer, ForeignKey("product_size_variants.id"), nullable=True)
    status_from = Column(Enum(StockStatus))
    status_to = Column(Enum(StockStatus))
    quantity_change = Column(Integer)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)
    supply_id = Column(Integer, ForeignKey("supplies.id"), nullable=True)
    previous_balance = Column(Integer)
    new_balance = Column(Integer)
    changed_at = Column(DateTime, default=datetime.utcnow)
    source = Column(String(50))

    __table_args__ = (
        Index("idx_balance_history_product", "product_nm_id", "changed_at"),
    )
