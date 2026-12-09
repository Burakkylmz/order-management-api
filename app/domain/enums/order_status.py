from enum import StrEnum


class OrderStatus(StrEnum):
    """Phase 1 order lifecycle. Cancellation is not part of Phase 1."""

    DRAFT = "DRAFT"
    CONFIRMED = "CONFIRMED"
