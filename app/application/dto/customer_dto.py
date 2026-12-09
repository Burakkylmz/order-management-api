from dataclasses import dataclass
from datetime import datetime

from app.domain.entities import Customer


@dataclass(frozen=True)
class CustomerDto:
    id: int
    first_name: str
    last_name: str
    email: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_entity(cls, customer: Customer) -> CustomerDto:
        if (
            customer.id is None
            or customer.created_at is None
            or customer.updated_at is None
        ):
            raise ValueError("Only a persisted customer can be converted to a DTO.")
        return cls(
            id=customer.id,
            first_name=customer.first_name,
            last_name=customer.last_name,
            email=customer.email,
            created_at=customer.created_at,
            updated_at=customer.updated_at,
        )
