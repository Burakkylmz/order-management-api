from email_validator import EmailNotValidError, validate_email

from app.domain.exceptions import DomainValidationError


def normalize_email(raw: object) -> str:
    """Return the canonical form of an email address, or reject it.

    The address is trimmed and validated with ``email-validator`` without any
    deliverability (DNS) check. The result is case-folded, so addresses that
    differ only by case have the same canonical value. Full Unicode case
    folding is applied here because SQLite's ``lower()`` only handles ASCII.
    The canonical value is what the database stores, so the application rule and
    the case-insensitive unique index agree.
    """
    if not isinstance(raw, str):
        raise DomainValidationError("email must be a string.")
    try:
        info = validate_email(raw.strip(), check_deliverability=False)
    except EmailNotValidError as exc:
        raise DomainValidationError(f"email is not valid: {exc}") from None
    return info.normalized.casefold()
