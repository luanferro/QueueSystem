from sqlalchemy import String, Float, DateTime, Enum
from db.base import Base
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from utils.enums import OrderEnum
import uuid


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    data: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now)
    status: Mapped[OrderEnum] = mapped_column(Enum(OrderEnum, name="order_enum"), nullable=False, default=OrderEnum.PENDING)
    valor_total: Mapped[float] = mapped_column(Float, nullable=False)
    nome_cliente: Mapped[str] = mapped_column(String, nullable=False)
    nome_produto: Mapped[str] = mapped_column(String, nullable=False)
    product_id: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str] = mapped_column(String, nullable=False)