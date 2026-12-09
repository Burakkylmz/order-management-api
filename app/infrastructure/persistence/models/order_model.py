from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums.order_status import OrderStatus
from app.infrastructure.persistence.models.base import Base, timestamp_column
from app.infrastructure.persistence.models.customer_model import CustomerModel

if TYPE_CHECKING:
    from app.infrastructure.persistence.models.order_item_model import OrderItemModel

_STATUS_VALUES = ", ".join(f"'{status.value}'" for status in OrderStatus)


class OrderModel(Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="status_valid"),
        CheckConstraint("total_amount_minor >= 0", name="total_non_negative"),
        Index("ix_orders_customer_id", "customer_id"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # A customer with orders cannot be deleted (RESTRICT).
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT")
    )
    status: Mapped[str] = mapped_column(
        String(20), server_default=OrderStatus.DRAFT.value
    )
    # Integer minor currency units. BigInteger: the maximum total exceeds 32 bits.
    total_amount_minor: Mapped[int] = mapped_column(BigInteger, server_default="0")
    created_at: Mapped[datetime] = timestamp_column()
    updated_at: Mapped[datetime] = timestamp_column()

    customer: Mapped[CustomerModel] = relationship()
    # Items belong to the order and are deleted with it (CASCADE).
    items: Mapped[list[OrderItemModel]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="OrderItemModel.id",
    )
