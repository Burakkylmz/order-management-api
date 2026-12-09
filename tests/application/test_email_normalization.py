import pytest

from app.application.email_normalization import normalize_email
from app.domain.exceptions import DomainValidationError


def test_email_is_trimmed_and_lowercased() -> None:
    assert (
        normalize_email("  Ada.Lovelace@Example.COM \n") == "ada.lovelace@example.com"
    )


def test_addresses_differing_only_by_case_get_the_same_canonical_value() -> None:
    assert normalize_email("USER@example.com") == normalize_email("user@EXAMPLE.com")


def test_full_unicode_case_folding_is_applied() -> None:
    """SQLite's lower() cannot do this, so the application must."""
    assert normalize_email("STRASSE@example.com") == normalize_email(
        "Straße@example.com"
    )
    assert normalize_email("İSTANBUL@example.com") == normalize_email(
        "i̇stanbul@example.com"
    )


def test_canonical_value_is_stable() -> None:
    once = normalize_email("Ada@Example.com")

    assert normalize_email(once) == once


def test_no_deliverability_check_is_made() -> None:
    # The domain does not exist. Only the syntax is validated.
    assert normalize_email("someone@no-such-domain-for-tests.example.org")


@pytest.mark.parametrize(
    "email",
    [
        "",
        "   ",
        "not-an-email",
        "a@",
        "@example.com",
        "a b@example.com",
        "a@b",
        None,
        42,
    ],
)
def test_invalid_addresses_are_rejected(email: object) -> None:
    with pytest.raises(DomainValidationError):
        normalize_email(email)
