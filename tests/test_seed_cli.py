"""The seeding command line entry point, ``python -m app.seed``.

Exit codes and output are checked on real processes. Each runs in its own
project folder with a copy of the shipped configuration and dataset, and on a
temporary database.
"""

import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import traceback
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, closing, contextmanager
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event

import app.bootstrap
from app import seed
from app.application.contracts.unit_of_work import UnitOfWorkFactory
from app.application.seeding import database_seeder
from app.application.seeding.contracts import SeedDatasetError, SeedingError
from app.application.seeding.database_seeder import SeedRecordError
from app.application.seeding.dataset import SeedDataset
from app.application.seeding.joining_unit_of_work import SeedTransactionAbortedError
from app.infrastructure.configuration.settings import DatabaseSettings
from app.infrastructure.seeding.json_dataset_loader import JsonSeedDatasetLoader
from app.main import create_app
from tests.conftest import PROJECT_ROOT

TABLES = ("customers", "products", "orders", "order_items", "seed_executions")
EMPTY = (0, 0, 0, 0, 0)
SEEDED = (20, 30, 50, 150, 1)
SENTINEL = "sentinel.person@secret-domain.test"
_LOG_LINE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z (INFO|WARNING|ERROR) app\.\S+: "
)

Run = subprocess.CompletedProcess[str]


@pytest.fixture(autouse=True)
def no_inherited_switch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OMA_SEED_ENABLED", raising=False)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    shutil.copytree(PROJECT_ROOT / "config" / "seed", root / "config" / "seed")
    shutil.copy(PROJECT_ROOT / "config" / "settings.yaml", root / "config")
    return root


@pytest.fixture
def database(tmp_path: Path) -> Path:
    """The file behind the ``database_url`` fixture of every test."""
    return tmp_path / "test.db"


@pytest.fixture
def migrated(alembic_config: Config, database: Path) -> Path:
    command.upgrade(alembic_config, "head")
    return database


def _run(project: Path, **environment: str) -> Run:
    """Run the CLI. The database URL comes from the autouse fixture."""
    env = dict(os.environ) | {"PYTHONPATH": str(PROJECT_ROOT)} | environment
    return subprocess.run(
        [sys.executable, "-m", "app.seed"],
        cwd=project,
        env=env,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )


def _enabled(project: Path, **environment: str) -> Run:
    return _run(project, OMA_SEED_ENABLED="true", **environment)


def _assert_log_format(result: Run) -> None:
    """Every record is on standard error, with a UTC timestamp and a level."""
    assert result.stdout == ""
    lines = result.stderr.splitlines()
    assert lines
    assert all(_LOG_LINE.match(line) for line in lines), result.stderr


def _execute(database: Path, sql: str, *parameters: Any) -> list[tuple[Any, ...]]:
    with closing(sqlite3.connect(database)) as connection, connection:
        return connection.execute(sql, parameters).fetchall()


def _counts(database: Path) -> tuple[int, ...]:
    return tuple(
        _execute(database, f"SELECT COUNT(*) FROM {table}")[0][0] for table in TABLES
    )


def _edit_dataset(
    project: Path, name: str, change: Callable[[dict[str, Any]], None]
) -> None:
    path = project / "config" / "seed" / name
    document = json.loads(path.read_text(encoding="utf-8"))
    change(document)
    path.write_text(json.dumps(document), encoding="utf-8")


# Disabled


def test_disabled_run_does_not_touch_database_or_dataset(
    project: Path, tmp_path: Path
) -> None:
    """CLI-004 and CLI-005."""
    folder = tmp_path / "never_created"
    shutil.rmtree(project / "config" / "seed")

    result = _run(
        project, OMA_DATABASE__URL=f"sqlite:///{(folder / 'x.db').as_posix()}"
    )

    assert result.returncode == 0, result.stderr
    assert "INFO app.seed: Database seeding is disabled" in result.stderr
    _assert_log_format(result)
    # Creating the engine would already create the folder of the database.
    assert not folder.exists()


# Successful outcomes


def test_seeding_succeeds_and_can_be_repeated(project: Path, migrated: Path) -> None:
    """CLI-006 and CLI-007."""
    first = _enabled(project)

    assert first.returncode == 0, first.stderr
    assert "INFO app.seed: Database seeding started." in first.stderr
    assert "Database seeding completed: 20 customers" in first.stderr
    _assert_log_format(first)
    assert _counts(migrated) == SEEDED

    second = _enabled(project)

    assert second.returncode == 0, second.stderr
    assert "Seeding is already recorded" in second.stderr
    _assert_log_format(second)
    assert _counts(migrated) == SEEDED


def test_existing_data_is_protected(project: Path, migrated: Path) -> None:
    """CLI-008."""
    _execute(
        migrated,
        "INSERT INTO products (name, price_minor, is_active, created_at, updated_at) "
        "VALUES ('Existing', 100, 1, '2026-01-01', '2026-01-01')",
    )

    result = _enabled(project)

    assert result.returncode == 0, result.stderr
    assert "WARNING app.application.seeding.database_seeder" in result.stderr
    _assert_log_format(result)
    assert _counts(migrated) == (0, 1, 0, 0, 1)


# Failures


@pytest.mark.parametrize(
    "environment",
    [
        {"OMA_SEED_ENABLED": "maybe"},
        {"OMA_SEED_ENABLED": ""},
        {"OMA_DATABASE__BUSY_TIMEOUT_MS": "-1"},
        {"OMA_DATABASE": "{not json"},
    ],
    ids=["not-a-boolean", "empty", "database-setting", "unparsable"],
)
def test_invalid_configuration_fails(
    project: Path, database: Path, environment: dict[str, str]
) -> None:
    """CLI-009."""
    result = _run(project, **environment)

    assert result.returncode == 1
    assert "ERROR app.seed: Invalid configuration:" in result.stderr
    _assert_log_format(result)
    assert not database.exists()


def _break_json(project: Path) -> None:
    (project / "config" / "seed" / "orders.json").write_text("{", encoding="utf-8")


def _remove_file(project: Path) -> None:
    (project / "config" / "seed" / "products.json").unlink()


def _break_a_business_rule(project: Path) -> None:
    def change(document: dict[str, Any]) -> None:
        document["products"][-1]["price"] = "0"

    _edit_dataset(project, "products.json", change)


@pytest.mark.parametrize("damage", [_break_json, _remove_file, _break_a_business_rule])
def test_invalid_dataset_fails_and_writes_nothing(
    project: Path, migrated: Path, damage: Callable[[Path], None]
) -> None:
    """CLI-010."""
    damage(project)

    result = _enabled(project)

    assert result.returncode == 1
    assert "Database seeding failed (invalid dataset)" in result.stderr
    _assert_log_format(result)
    assert _counts(migrated) == EMPTY


def test_locked_database_fails(project: Path, migrated: Path) -> None:
    """CLI-011."""
    with closing(sqlite3.connect(migrated, isolation_level=None)) as holder:
        holder.execute("BEGIN IMMEDIATE")

        result = _enabled(project, OMA_DATABASE__BUSY_TIMEOUT_MS="100")

    assert result.returncode == 1
    assert "Database seeding failed (database failure)" in result.stderr
    assert "DatabaseBusyError" in result.stderr
    _assert_log_format(result)
    assert _counts(migrated) == EMPTY


def test_damaged_database_fails(project: Path, database: Path) -> None:
    """CLI-011."""
    database.write_bytes(b"this is not an SQLite database " * 100)

    result = _enabled(project)

    assert result.returncode == 1
    assert "Database seeding failed (database failure)" in result.stderr
    _assert_log_format(result)


def test_unmigrated_database_fails_without_creating_tables(
    project: Path, database: Path
) -> None:
    """CLI-016. SQLite creates the empty file when it connects, but no schema."""
    result = _enabled(project)

    assert result.returncode == 1
    assert "migrations are applied" in result.stderr
    _assert_log_format(result)
    assert _execute(database, "SELECT name FROM sqlite_master") == []


def test_unexpected_exception_fails_without_its_message(
    project: Path,
    migrated: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def explode(self: JsonSeedDatasetLoader) -> None:
        raise ZeroDivisionError(SENTINEL)

    monkeypatch.chdir(project)
    monkeypatch.setenv("OMA_SEED_ENABLED", "true")
    monkeypatch.setattr(JsonSeedDatasetLoader, "load", explode)

    with caplog.at_level(logging.INFO):
        assert seed.main() == 1

    assert "unexpected error" in caplog.text
    assert "ZeroDivisionError" in caplog.text
    assert SENTINEL not in caplog.text


# Transaction failures


@contextmanager
def _commit_blocked_by_a_reader(database: Path) -> Iterator[None]:
    """An open read transaction lets the seeder write but not COMMIT."""
    with closing(sqlite3.connect(database, isolation_level=None)) as reader:
        reader.execute("BEGIN")
        reader.execute("SELECT COUNT(*) FROM customers").fetchone()
        yield


@contextmanager
def _commit_violating_a_deferred_constraint(database: Path) -> Iterator[None]:
    """The marker insert leaves a violation that only COMMIT checks."""
    with closing(sqlite3.connect(database)) as connection:
        connection.executescript(
            "CREATE TABLE parent (id INTEGER PRIMARY KEY);"
            "CREATE TABLE child (parent_id INTEGER REFERENCES parent (id) "
            "DEFERRABLE INITIALLY DEFERRED);"
            "CREATE TRIGGER at_commit AFTER INSERT ON seed_executions "
            "BEGIN INSERT INTO child VALUES (99); END;"
        )
    try:
        yield
    finally:
        with closing(sqlite3.connect(database)) as connection:
            connection.executescript(
                "DROP TRIGGER at_commit; DROP TABLE child; DROP TABLE parent;"
            )


@pytest.mark.parametrize(
    ("failure", "error_type"),
    [
        (_commit_blocked_by_a_reader, "DatabaseBusyError"),
        (_commit_violating_a_deferred_constraint, "IntegrityError"),
    ],
    ids=["locked-commit", "deferred-constraint"],
)
def test_a_failed_commit_leaves_nothing_and_can_be_retried(
    project: Path,
    migrated: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure: Callable[[Path], AbstractContextManager[None]],
    error_type: str,
) -> None:
    monkeypatch.chdir(project)
    monkeypatch.setenv("OMA_SEED_ENABLED", "true")
    monkeypatch.setenv("OMA_DATABASE__BUSY_TIMEOUT_MS", "100")
    statements: list[str] = []
    disposed: list[Engine] = []
    create = app.bootstrap.create_db_engine

    def tracked(settings: DatabaseSettings) -> Engine:
        engine = create(settings)
        event.listen(engine, "engine_disposed", disposed.append)
        event.listen(
            engine,
            "before_cursor_execute",
            lambda *args: statements.append(args[2]),
        )
        return engine

    with failure(migrated):
        result = _run(project)
        monkeypatch.setattr(app.bootstrap, "create_db_engine", tracked)
        assert seed.main() == 1
        monkeypatch.setattr(app.bootstrap, "create_db_engine", create)

    assert result.returncode == 1
    assert "Database seeding failed (database failure)" in result.stderr
    assert error_type in result.stderr
    assert "@" not in result.stdout + result.stderr  # no dataset email address
    _assert_log_format(result)
    # The marker was written, so it was the COMMIT that failed.
    assert any(s.startswith("INSERT INTO seed_executions") for s in statements)
    assert len(disposed) == 1
    assert _counts(migrated) == EMPTY

    retried = _run(project)

    assert retried.returncode == 0, retried.stderr
    assert _counts(migrated) == SEEDED


def test_an_aborted_transaction_is_reported_and_writes_nothing(
    project: Path,
    migrated: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """No shipped code swallows an error, so one is injected that does."""
    create_records = database_seeder._create_records

    def swallowing(dataset: SeedDataset, uow_factory: UnitOfWorkFactory) -> None:
        create_records(dataset, uow_factory)
        try:
            with uow_factory.write():
                raise RuntimeError(SENTINEL)
        except RuntimeError:
            pass

    monkeypatch.chdir(project)
    monkeypatch.setenv("OMA_SEED_ENABLED", "true")
    monkeypatch.setattr(database_seeder, "_create_records", swallowing)

    with caplog.at_level(logging.INFO):
        assert seed.main() == 1

    assert "Database seeding failed (transaction failure)" in caplog.text
    assert "SeedTransactionAbortedError" in caplog.text
    assert SENTINEL not in caplog.text
    assert _counts(migrated) == EMPTY


# Resources


@pytest.mark.parametrize(
    ("damage", "upgrade", "exit_code"),
    [(None, True, 0), (_break_json, True, 1), (None, False, 1)],
    ids=["success", "invalid-dataset", "database-failure"],
)
def test_database_resources_are_disposed(
    project: Path,
    alembic_config: Config,
    monkeypatch: pytest.MonkeyPatch,
    damage: Callable[[Path], None] | None,
    upgrade: bool,
    exit_code: int,
) -> None:
    """CLI-012."""
    if upgrade:
        command.upgrade(alembic_config, "head")
    if damage is not None:
        damage(project)
    monkeypatch.chdir(project)
    monkeypatch.setenv("OMA_SEED_ENABLED", "true")
    created: list[Engine] = []
    disposed: list[Engine] = []
    create = app.bootstrap.create_db_engine

    def tracked(settings: DatabaseSettings) -> Engine:
        engine = create(settings)
        event.listen(engine, "engine_disposed", disposed.append)
        created.append(engine)
        return engine

    monkeypatch.setattr(app.bootstrap, "create_db_engine", tracked)

    assert seed.main() == exit_code
    assert len(created) == 1
    assert disposed == created


# Sensitive values


def _reject_customers_with(database: Path, message: str) -> None:
    """Make SQLite itself raise an error that quotes ``message``."""
    _execute(
        database,
        "CREATE TRIGGER reject_customer BEFORE INSERT ON customers "
        f"BEGIN SELECT RAISE(ABORT, '{message}'); END",
    )


def test_exception_cause_chain_is_not_printed(project: Path, migrated: Path) -> None:
    """CLI-013: the sentinel is in the cause chain, but never in the output."""
    _reject_customers_with(migrated, SENTINEL)

    # Control: an ordinary traceback of this failure does show the value.
    with pytest.raises(Exception) as caught:
        with app.bootstrap.database_seeder(
            seed.load_settings().model_copy(update={"seed_enabled": True})
        ) as seeder:
            seeder.run()
    assert SENTINEL in "".join(traceback.format_exception(caught.value))

    result = _enabled(project)

    assert result.returncode == 1
    assert SENTINEL not in result.stdout + result.stderr
    assert "Traceback" not in result.stderr
    assert "customer 'cust-001'" in result.stderr
    assert "SeedRecordError <- IntegrityError <- IntegrityError" in result.stderr
    _assert_log_format(result)


def _email_as_record_key(project: Path) -> None:
    def change(document: dict[str, Any]) -> None:
        document["customers"][0].update(key=SENTINEL, first_name="")

    def point(document: dict[str, Any]) -> None:
        for order in document["orders"]:
            if order["customer"] == "cust-001":
                order["customer"] = SENTINEL

    _edit_dataset(project, "customers.json", change)
    _edit_dataset(project, "orders.json", point)


def _email_as_property_name(project: Path) -> None:
    def change(document: dict[str, Any]) -> None:
        document["customers"][0][SENTINEL] = 1

    _edit_dataset(project, "customers.json", change)


def _invalid_email(project: Path) -> None:
    def change(document: dict[str, Any]) -> None:
        document["customers"][0]["email"] = "sentinel.person@@secret-domain.test"

    _edit_dataset(project, "customers.json", change)


def _token_as_record_key(project: Path) -> None:
    """A sensitive value that does not look like an email address."""

    def change(document: dict[str, Any]) -> None:
        document["customers"][0].update(key="sentinel-token", first_name="")

    def point(document: dict[str, Any]) -> None:
        for order in document["orders"]:
            if order["customer"] == "cust-001":
                order["customer"] = "sentinel-token"

    _edit_dataset(project, "customers.json", change)
    _edit_dataset(project, "orders.json", point)


def _token_as_property_name(project: Path) -> None:
    def change(document: dict[str, Any]) -> None:
        document["customers"][0]["sentinel-api-key"] = 1

    _edit_dataset(project, "customers.json", change)


@pytest.mark.parametrize(
    ("damage", "reference"),
    [
        (_email_as_record_key, "customer (key withheld)"),
        (_token_as_record_key, "customer (key withheld)"),
        (_email_as_property_name, "record customers.0."),
        (_token_as_property_name, "record customers.0."),
        (_invalid_email, "customer 'cust-001'"),
    ],
)
def test_dataset_values_are_not_logged(
    project: Path, migrated: Path, damage: Callable[[Path], None], reference: str
) -> None:
    """CLI-013."""
    damage(project)

    result = _enabled(project)

    assert result.returncode == 1
    assert "sentinel" not in result.stderr
    assert "secret-domain" not in result.stderr
    assert reference in result.stderr


@pytest.mark.parametrize(
    "environment",
    [
        {"OMA_SEED_ENABLED": SENTINEL},
        {"OMA_DATABASE": "{" + SENTINEL},
        {
            "OMA_SEED_ENABLED": "true",
            "OMA_DATABASE__URL": "postgresql://user:sentinel-password@host/db",
        },
    ],
    ids=["rejected-value", "unparsable-value", "database-credentials"],
)
def test_configuration_values_are_not_logged(
    project: Path, environment: dict[str, str]
) -> None:
    """CLI-013."""
    result = _run(project, **environment)

    assert result.returncode == 1
    assert "sentinel" not in result.stdout + result.stderr
    assert "Traceback" not in result.stderr


def test_a_broken_settings_file_is_not_quoted(project: Path) -> None:
    """CLI-009 and CLI-013: the YAML parser quotes an undefined alias."""
    (project / "config" / "settings.local.yaml").write_text(
        "password: *sentinel-alias\n", encoding="utf-8"
    )

    result = _run(project)

    assert result.returncode == 1
    assert "Invalid configuration" in result.stderr
    assert "sentinel" not in result.stderr


@pytest.mark.parametrize(
    ("error", "detail"),
    [
        (
            SeedDatasetError("orders.json: malformed JSON at line 3, column 7."),
            "orders.json is malformed at line 3, column 7.",
        ),
        (
            SeedDatasetError("orders.json: an object repeats a property."),
            "Check orders.json.",
        ),
        (
            SeedDatasetError("The seed files have different dataset_version."),
            "Check the files in config/seed.",
        ),
        (
            SeedRecordError("order", "order-007"),
            "Seeding failed at order 'order-007'.",
        ),
        (
            SeedRecordError("product", "prod-0012345"),
            "Seeding failed at product (key withheld).",
        ),
        (SeedTransactionAbortedError(), "The seeding transaction was aborted."),
        # An unexpected form of the message is never copied.
        (SeedRecordError("invoice", SENTINEL), "A dataset record was rejected."),
    ],
)
def test_seeding_details_are_rebuilt(error: SeedingError, detail: str) -> None:
    assert seed._seeding_detail(error) == detail


def test_the_formatter_drops_tracebacks() -> None:
    """A library that logs ``exc_info`` cannot print an exception chain."""
    try:
        raise ValueError(SENTINEL)
    except ValueError:
        record = logging.LogRecord(
            "x", logging.ERROR, __file__, 1, "failed", None, sys.exc_info()
        )

    text = seed._SafeUtcFormatter().format(record)

    assert SENTINEL not in text
    assert "traceback suppressed: ValueError" in text


# The API


def test_api_startup_never_seeds(
    migrated: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """CLI-014: even with seeding enabled."""

    def forbidden(self: JsonSeedDatasetLoader) -> None:
        raise AssertionError("the dataset must not be read")

    monkeypatch.chdir(PROJECT_ROOT)
    monkeypatch.setenv("OMA_SEED_ENABLED", "true")
    monkeypatch.setattr(JsonSeedDatasetLoader, "load", forbidden)

    with TestClient(create_app()) as client:
        assert client.get("/health").status_code == 200

    assert _counts(migrated) == EMPTY
