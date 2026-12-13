"""Command line entry point of database seeding.

Run it from the project root, after the migrations::

    uv run --locked python -m app.seed

It does nothing unless ``seed_enabled`` is set. The exit code is 0 when seeding
is disabled or ends in any expected outcome, and 1 on every failure.

Log records go to standard error and never contain a traceback or the message of
an exception, because both can carry submitted values.
"""

import logging
import re
import time

from sqlalchemy.exc import SQLAlchemyError

from app.application.exceptions import ApplicationError, DatabaseBusyError
from app.application.seeding.contracts import SeedDatasetError, SeedingError
from app.application.seeding.database_seeder import SeedRecordError
from app.application.seeding.joining_unit_of_work import SeedTransactionAbortedError
from app.bootstrap import database_seeder
from app.domain.exceptions import DomainError
from app.infrastructure.configuration.settings import load_settings
from app.infrastructure.error_reporting import describe_error, error_chain

logger = logging.getLogger("app.seed")

_FILES = "customers|products|orders"
_JSON_SYNTAX = re.compile(
    rf"({_FILES})\.json: malformed JSON at line (\d+), column (\d+)\."
)
_RECORD_POSITION = re.compile(rf"({_FILES})\.json: ({_FILES})\.(\d{{1,6}})")
_SEED_FILE = re.compile(rf"({_FILES})\.json: ")
_REJECTED_RECORD = re.compile(
    r"Seeding failed at (customer|product|order) '(.*)'\.", re.DOTALL
)
# The form of the keys in the shipped dataset. Any other key is withheld.
_SHIPPED_KEY = re.compile(r"(?:cust|prod|order)-[0-9]{3}")


class _SafeUtcFormatter(logging.Formatter):
    """UTC timestamps. A traceback is replaced by the exception type."""

    converter = staticmethod(time.gmtime)

    def formatException(self, ei: object) -> str:
        error_type = ei[0] if isinstance(ei, tuple) else None
        return f"(traceback suppressed: {getattr(error_type, '__name__', 'unknown')})"


def _configure_logging() -> None:
    handler = logging.StreamHandler()  # standard error
    handler.setFormatter(
        _SafeUtcFormatter(
            "%(asctime)s %(levelname)s %(name)s: %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%SZ",
        )
    )
    logging.basicConfig(level=logging.INFO, handlers=[handler])


def _seeding_detail(error: SeedingError) -> str:
    """Rebuild the detail from fixed words and numbers.

    The original messages can hold a record key or a property name of the
    dataset, so they are only parsed, never printed.
    """
    message = str(error)
    if isinstance(error, SeedRecordError):
        rejected = _REJECTED_RECORD.fullmatch(message)
        if rejected is None:
            return "A dataset record was rejected."
        kind, key = rejected.groups()
        reference = f"'{key}'" if _SHIPPED_KEY.fullmatch(key) else "(key withheld)"
        return f"Seeding failed at {kind} {reference}."
    if isinstance(error, SeedTransactionAbortedError):
        return "The seeding transaction was aborted."
    if syntax := _JSON_SYNTAX.fullmatch(message):
        name, line, column = syntax.groups()
        return f"{name}.json is malformed at line {line}, column {column}."
    if position := _RECORD_POSITION.match(message):
        name, collection, index = position.groups()
        return f"Check {name}.json, record {collection}.{index}."
    if file := _SEED_FILE.match(message):
        return f"Check {file[1]}.json."
    return "Check the files in config/seed."


def _category(error: Exception) -> str:
    chain = list(error_chain(error))

    def found(*types: type[BaseException]) -> bool:
        return any(isinstance(item, types) for item in chain)

    if found(SeedDatasetError):
        return "invalid dataset"
    if found(SQLAlchemyError, DatabaseBusyError, OSError):
        return "database failure"
    if found(SeedTransactionAbortedError):
        return "transaction failure"
    if isinstance(error, SeedRecordError) and any(
        isinstance(item, (DomainError, ApplicationError)) for item in chain[1:]
    ):
        return "invalid dataset"
    return "unexpected error"


def _log_failure(error: Exception) -> None:
    category = _category(error)
    detail = _seeding_detail(error) if isinstance(error, SeedingError) else ""
    if category == "database failure":
        detail = f"{detail} Check the database and that migrations are applied."
    logger.error(
        "Database seeding failed (%s).%s [errors: %s]",
        category,
        f" {detail.strip()}" if detail else "",
        describe_error(error),
    )


def main() -> int:
    """Run the seeder if it is enabled and return the process exit code."""
    _configure_logging()
    try:
        settings = load_settings()
    except Exception as exc:
        logger.error("Invalid configuration: %s", describe_error(exc))
        return 1

    if not settings.seed_enabled:
        logger.info("Database seeding is disabled; nothing to do.")
        return 0

    logger.info("Database seeding started.")
    try:
        with database_seeder(settings) as seeder:
            seeder.run()  # logs its own outcome
    except Exception as exc:
        _log_failure(exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
