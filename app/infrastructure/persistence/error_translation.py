"""Recognize known SQLite failures so they can be translated (DEC-062).

Only failures that are understood are translated. Anything else is left alone.
"""

from sqlalchemy.exc import IntegrityError, OperationalError

CUSTOMER_EMAIL_INDEX = "uq_customers_email_normalized"


def _message(exc: Exception) -> str:
    return str(getattr(exc, "orig", exc)).lower()


def is_database_locked(exc: OperationalError) -> bool:
    """A temporary lock failure: another connection holds the database."""
    message = _message(exc)
    return "database is locked" in message or "database table is locked" in message


def is_customer_email_conflict(exc: IntegrityError) -> bool:
    message = _message(exc)
    return "unique constraint failed" in message and (
        CUSTOMER_EMAIL_INDEX in message or "customers.email" in message
    )


def is_duplicate_order_item(exc: IntegrityError) -> bool:
    """The unique pair (order_id, product_id) of ``order_items`` was violated."""
    message = _message(exc)
    return (
        "unique constraint failed" in message
        and "order_items.order_id" in message
        and "order_items.product_id" in message
    )


def is_foreign_key_violation(exc: IntegrityError) -> bool:
    return "foreign key constraint failed" in _message(exc)
