from datetime import datetime

from sqlalchemy import Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.persistence.models.base import Base, timestamp_column


class CustomerModel(Base):
    __tablename__ = "customers"
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    # No length limit: the maximum email length is not approved yet (Q11).
    email: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = timestamp_column()
    updated_at: Mapped[datetime] = timestamp_column()


# Email is unique case-insensitively. The original case is stored unchanged.
# Whether it is also returned unchanged is still open (Q11, AQ-6).
Index("uq_customers_email_normalized", func.lower(CustomerModel.email), unique=True)
