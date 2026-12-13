"""The startup chain never prints a configuration or database value.

The chain is Alembic, the seeder and Uvicorn (see the Dockerfile ``CMD``). Every
value here is synthetic. Real processes run in their own project folder on
temporary databases. The seeder's error output is covered in ``test_seed_cli``.

Not covered: the image itself and errors while serving requests.
"""

import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.request
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.util import CommandError
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError, field_validator
from sqlalchemy import Engine, event

import app.bootstrap
from app.infrastructure.configuration.settings import DatabaseSettings, Settings
from app.infrastructure.error_reporting import describe_error
from app.infrastructure.persistence.database import create_db_engine
from app.main import create_app
from tests.conftest import PROJECT_ROOT

SENTINEL = "zzsentinel-value"
UVICORN_STARTED = "STUB-UVICORN-STARTED"

Run = subprocess.CompletedProcess[str]


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    for folder in ("config", "migrations"):
        shutil.copytree(
            PROJECT_ROOT / folder,
            root / folder,
            ignore=shutil.ignore_patterns("__pycache__", "settings.local.yaml"),
        )
    shutil.copy(PROJECT_ROOT / "alembic.ini", root)
    return root


@pytest.fixture
def database(tmp_path: Path) -> Path:
    return tmp_path / "chain.db"


def _environment(database: Path, settings: dict[str, str]) -> dict[str, str]:
    """No inherited ``OMA_`` variable, only the database and ``settings``."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("OMA_")}
    env["PYTHONPATH"] = str(PROJECT_ROOT)
    if "OMA_DATABASE" not in settings:
        env["OMA_DATABASE__URL"] = f"sqlite:///{database.as_posix()}"
    return env | settings


def _process(argv: list[str], project: Path, env: dict[str, str]) -> Run:
    return subprocess.run(
        argv,
        cwd=project,
        env=env,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )


def _alembic(project: Path, database: Path, *args: str, **settings: str) -> Run:
    return _process(
        [sys.executable, "-m", "alembic", *args],
        project,
        _environment(database, settings),
    )


def _assert_no_sensitive_output(result: Run) -> None:
    """SEC-010."""
    output = (result.stdout + result.stderr).lower()
    assert SENTINEL not in output
    assert "input_value" not in output
    assert "traceback" not in output


def _assert_safe_failure(result: Run) -> None:
    assert result.returncode != 0
    assert "FAILED: Migration failed [" in result.stdout
    _assert_no_sensitive_output(result)


def _tables(database: Path) -> set[str]:
    with closing(sqlite3.connect(database)) as connection:
        return {row[0] for row in connection.execute("SELECT name FROM sqlite_master")}


def _reject_the_version_row(database: Path) -> None:
    """Make a migration fail inside SQLite with a message that holds a value."""
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.executescript(
            "CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL, "
            "CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num));"
            "CREATE TRIGGER reject BEFORE INSERT ON alembic_version "
            f"BEGIN SELECT RAISE(ABORT, '{SENTINEL}'); END;"
        )


# Configuration failures


@pytest.mark.parametrize(
    ("settings", "reported"),
    [
        pytest.param(
            {"OMA_SEED_ENABLED": SENTINEL}, "seed_enabled", id="SEC-001-seed-switch"
        ),
        pytest.param(
            {"OMA_DATABASE__BUSY_TIMEOUT_MS": SENTINEL},
            "database.busy_timeout_ms",
            id="SEC-002-number",
        ),
        pytest.param(
            {"OMA_DATABASE": f'"postgresql://user:{SENTINEL}@host/db"'},
            "database",
            id="SEC-002-password-in-rejected-value",
        ),
        pytest.param(
            {"OMA_DATABASE": "{" + SENTINEL}, "SettingsError", id="SEC-002-unparsable"
        ),
        pytest.param(
            {"OMA_DATABASE__URL": f"postgresql://user:pw@host:{SENTINEL}/db"},
            "ValueError",
            id="SEC-002-url-port",
        ),
        pytest.param(
            {"OMA_DATABASE__URL": f"{SENTINEL}://user:pw@host/db"},
            "ArgumentError",
            id="SEC-002-url-dialect",
        ),
        pytest.param(
            {"OMA_DATABASE__URL": f"sqlite:///alembic.ini/{SENTINEL}/x.db"},
            "Error",
            id="SEC-002-url-path",
        ),
    ],
)
def test_invalid_environment_values_are_not_printed(
    project: Path, database: Path, settings: dict[str, str], reported: str
) -> None:
    result = _alembic(project, database, "upgrade", "head", **settings)

    _assert_safe_failure(result)
    assert reported in result.stdout
    assert not database.exists()


@pytest.mark.parametrize(
    "content",
    [
        pytest.param(f"password: *{SENTINEL}\n", id="quoted-by-the-parser"),
        pytest.param(f'password: "{SENTINEL}\n', id="unterminated"),
        pytest.param(f"database:\n  url: [{SENTINEL}]\n", id="wrong-type"),
    ],
)
def test_invalid_yaml_is_not_quoted(
    project: Path, database: Path, content: str
) -> None:
    """SEC-003. The file is the only source of the URL in the wrong-type case."""
    (project / "config" / "settings.local.yaml").write_text(content, encoding="utf-8")
    env = _environment(database, {})
    if content.startswith("database:"):
        del env["OMA_DATABASE__URL"]

    result = _process(
        [sys.executable, "-m", "alembic", "upgrade", "head"], project, env
    )

    _assert_safe_failure(result)


# Exception chains


@pytest.mark.parametrize("cause", ["configuration", "database"])
def test_raised_traceback_carries_no_cause(
    project: Path, database: Path, cause: str
) -> None:
    """SEC-004: even ``--raiseerr`` shows only the safe error."""
    settings = {}
    if cause == "configuration":
        settings = {"OMA_SEED_ENABLED": SENTINEL}
    else:
        _reject_the_version_row(database)

    result = _alembic(project, database, "--raiseerr", "upgrade", "head", **settings)

    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "CommandError: Migration failed [" in output
    assert SENTINEL not in output
    assert "input_value" not in output
    assert "direct cause" not in output
    assert "During handling" not in output


def test_programmatic_upgrade_suppresses_the_original_error(
    alembic_config: Config, database_url: str
) -> None:
    """SEC-004."""
    database = Path(database_url.removeprefix("sqlite:///"))
    _reject_the_version_row(database)

    with pytest.raises(CommandError) as caught:
        command.upgrade(alembic_config, "head")

    error = caught.value
    assert error.__cause__ is None and error.__suppress_context__
    # Control: the value really was part of the original chain.
    assert SENTINEL in str(error.__context__)
    assert SENTINEL not in str(error)


# Success, offline mode and the URL override


def test_online_migration_succeeds(project: Path, database: Path) -> None:
    """SEC-005."""
    result = _alembic(project, database, "upgrade", "head")

    assert result.returncode == 0, result.stderr
    assert {"customers", "seed_executions", "alembic_version"} <= _tables(database)


def test_offline_migration_succeeds(project: Path, database: Path) -> None:
    """SEC-006: SQL is printed and no database is touched."""
    result = _alembic(project, database, "upgrade", "head", "--sql")

    assert result.returncode == 0, result.stderr
    assert "CREATE TABLE seed_executions" in result.stdout
    assert not database.exists()


def test_offline_failure_is_safe(project: Path, database: Path) -> None:
    """SEC-006 and SEC-008."""
    result = _alembic(
        project, database, "upgrade", "head", "--sql", OMA_SEED_ENABLED=SENTINEL
    )

    _assert_safe_failure(result)


def _override_url(project: Path, url: str) -> None:
    ini = project / "alembic.ini"
    text = ini.read_text(encoding="utf-8")
    ini.write_text(
        text.replace("[alembic]\n", f"[alembic]\nsqlalchemy.url = {url}\n", 1),
        encoding="utf-8",
    )


def test_explicit_url_wins_without_loading_the_settings(
    project: Path, database: Path, tmp_path: Path
) -> None:
    """SEC-007."""
    target = tmp_path / "override.db"
    _override_url(project, f"sqlite:///{target.as_posix()}")

    result = _alembic(
        project, database, "upgrade", "head", OMA_SEED_ENABLED="not-a-boolean"
    )

    assert result.returncode == 0, result.stderr
    assert "seed_executions" in _tables(target)
    assert not database.exists()


def test_bad_explicit_url_is_not_printed(project: Path, database: Path) -> None:
    """SEC-007 and SEC-010."""
    _override_url(project, f"postgresql://user:pw@host:{SENTINEL}/db")

    _assert_safe_failure(_alembic(project, database, "upgrade", "head"))


# Migration failures


@pytest.mark.parametrize(
    ("prepare", "reported"),
    [
        pytest.param(
            lambda db: db.write_bytes(b"not a database " * 100),
            "SQLITE_NOTADB",
            id="damaged-file",
        ),
        pytest.param(
            _reject_the_version_row, "SQLITE_CONSTRAINT", id="failing-statement"
        ),
    ],
)
def test_migration_failure_has_a_non_zero_exit_code(
    project: Path,
    database: Path,
    prepare: Callable[[Path], object],
    reported: str,
) -> None:
    """SEC-008: the failure is reported, not swallowed."""
    prepare(database)

    result = _alembic(project, database, "upgrade", "head")

    _assert_safe_failure(result)
    assert reported in result.stdout


def test_alembic_keeps_its_own_messages(project: Path, database: Path) -> None:
    """SEC-008."""
    result = _alembic(project, database, "upgrade", "no-such-revision")

    assert result.returncode != 0
    assert "no-such-revision" in result.stdout


# The whole chain


def _shell() -> str | None:
    found = shutil.which("sh")
    git = shutil.which("git")
    if found is None and git is not None:
        # Git for Windows has a shell that is usually not on PATH.
        candidate = Path(git).parents[1] / "bin" / "sh.exe"
        found = str(candidate) if candidate.exists() else None
    return found


def _run_chain(
    project: Path, database: Path, tmp_path: Path, settings: dict[str, str]
) -> Run:
    """Run the Dockerfile ``CMD`` on the host, with a stand-in for Uvicorn."""
    shell = _shell()
    if shell is None:
        pytest.skip("no POSIX shell")
    dockerfile = (PROJECT_ROOT / "Dockerfile").read_text(encoding="utf-8")
    match = re.search(r"^CMD (\[.*\])\s*$", dockerfile, re.MULTILINE)
    assert match is not None
    command_line = json.loads(match.group(1))[2]

    stubs = tmp_path / "stubs"
    stubs.mkdir()
    stub = stubs / "uvicorn"
    stub.write_bytes(f"#!/bin/sh\necho {UVICORN_STARTED}\n".encode())
    stub.chmod(0o755)

    env = _environment(database, {"OMA_SEED_ENABLED": "true"} | settings)
    python_folder = str(Path(sys.executable).parent)
    env["PATH"] = os.pathsep.join([str(stubs), python_folder, env["PATH"]])
    return _process([shell, "-c", command_line], project, env)


def test_chain_reaches_uvicorn_when_every_step_succeeds(
    project: Path, database: Path, tmp_path: Path
) -> None:
    """Control for SEC-009: the stand-in is what the chain starts."""
    result = _run_chain(project, database, tmp_path, {})

    assert result.returncode == 0, result.stderr
    assert "Database seeding completed" in result.stderr
    assert UVICORN_STARTED in result.stdout


@pytest.mark.parametrize(
    "settings",
    [
        pytest.param({"OMA_SEED_ENABLED": SENTINEL}, id="configuration"),
        pytest.param(
            {"OMA_DATABASE__URL": f"{SENTINEL}://user:pw@host/db"}, id="database-url"
        ),
    ],
)
def test_failed_migration_stops_the_chain(
    project: Path, database: Path, tmp_path: Path, settings: dict[str, str]
) -> None:
    """SEC-009 and SEC-010."""
    result = _run_chain(project, database, tmp_path, settings)

    _assert_safe_failure(result)
    assert "app.seed" not in result.stderr
    assert UVICORN_STARTED not in result.stdout


def test_failed_seeder_stops_the_chain(
    project: Path, database: Path, tmp_path: Path
) -> None:
    """SEC-009."""
    (project / "config" / "seed" / "orders.json").write_text("{", encoding="utf-8")

    result = _run_chain(project, database, tmp_path, {})

    assert result.returncode == 1
    assert "Database seeding failed" in result.stderr
    assert UVICORN_STARTED not in result.stdout


# Uvicorn started on its own


def _free_port() -> int:
    with closing(socket.socket()) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def _is_listening(port: int) -> bool:
    with closing(socket.socket()) as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def _uvicorn(port: int) -> list[str]:
    target = ["-m", "uvicorn", "app.main:create_app", "--factory"]
    return [sys.executable, *target, "--host", "127.0.0.1", "--port", str(port)]


def _assert_safe_server_failure(result: Run) -> None:
    """SEC-015 and SEC-016. A traceback of the safe error alone is expected."""
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "RuntimeError: Application startup failed [" in output
    assert SENTINEL not in output.lower()
    for marker in ("input_value", "direct cause", "During handling"):
        assert marker not in output
    assert "Uvicorn running" not in output


@pytest.mark.parametrize(
    ("settings", "reported"),
    [
        pytest.param(
            {"OMA_SEED_ENABLED": SENTINEL},
            "seed_enabled: bool_parsing",
            id="SEC-011-seed-switch",
        ),
        pytest.param(
            {"OMA_DATABASE__BUSY_TIMEOUT_MS": SENTINEL},
            "database.busy_timeout_ms: int_parsing",
            id="SEC-012-number",
        ),
        pytest.param(
            {"OMA_DATABASE": "{" + SENTINEL}, "SettingsError", id="SEC-012-unparsable"
        ),
        pytest.param(
            {"OMA_DATABASE": f'"postgresql://user:{SENTINEL}@host/db"'},
            "database: model_type",
            id="SEC-014-password-in-rejected-value",
        ),
        pytest.param(
            {"OMA_DATABASE__URL": f"postgresql://user:pw@host:{SENTINEL}/db"},
            "ValueError",
            id="SEC-014-url-port",
        ),
        pytest.param(
            {"OMA_DATABASE__URL": f"{SENTINEL}://user:pw@host/db"},
            "ArgumentError",
            id="SEC-014-url-dialect",
        ),
        pytest.param(
            {"OMA_DATABASE__URL": f"sqlite:///alembic.ini/{SENTINEL}/x.db"},
            "Error",
            id="SEC-014-url-path",
        ),
        pytest.param(
            {"OMA_DATABASE__URL": f"sqlite:///x.db?timeout={SENTINEL}"},
            "ValueError",
            id="SEC-014-url-query",
        ),
    ],
)
def test_server_does_not_print_invalid_values(
    project: Path, database: Path, settings: dict[str, str], reported: str
) -> None:
    # ``run`` kills the process if it unexpectedly keeps serving.
    result = _process(_uvicorn(_free_port()), project, _environment(database, settings))

    _assert_safe_server_failure(result)
    assert reported in result.stderr


@pytest.mark.parametrize(
    ("content", "reported"),
    [
        pytest.param(f"password: *{SENTINEL}\n", "ComposerError", id="alias"),
        pytest.param(f'password: "{SENTINEL}\n', "ScannerError", id="unterminated"),
        pytest.param(
            f"database:\n  url: [{SENTINEL}]\n",
            "database.url: string_type",
            id="wrong-type",
        ),
    ],
)
def test_server_does_not_quote_invalid_yaml(
    project: Path, database: Path, content: str, reported: str
) -> None:
    """SEC-013."""
    (project / "config" / "settings.local.yaml").write_text(content, encoding="utf-8")
    env = _environment(database, {})
    if content.startswith("database:"):
        del env["OMA_DATABASE__URL"]

    result = _process(_uvicorn(_free_port()), project, env)

    _assert_safe_server_failure(result)
    assert reported in result.stderr


def test_factory_suppresses_the_original_error(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """SEC-015."""
    monkeypatch.chdir(project)
    monkeypatch.setenv("OMA_SEED_ENABLED", SENTINEL)

    with pytest.raises(RuntimeError) as caught:
        create_app()

    error = caught.value
    assert error.__cause__ is None and error.__suppress_context__
    # Control: the value really was part of the original chain.
    assert SENTINEL in str(error.__context__)
    assert SENTINEL not in str(error)


def test_validator_messages_and_unknown_keys_are_not_described() -> None:
    """SEC-015: a future validator may quote the value in its message."""

    class Quoting(Settings):
        @field_validator("seed_enabled", mode="before")
        @classmethod
        def reject(cls, value: object) -> object:
            raise ValueError(f"cannot use {value}")

    class Keyed(BaseModel):
        labels: dict[str, int]

    with pytest.raises(ValidationError) as quoted:
        Quoting(database=DatabaseSettings(url="sqlite://"), seed_enabled=SENTINEL)
    with pytest.raises(ValidationError) as keyed:
        Keyed(labels={SENTINEL: "x"})

    assert SENTINEL in str(quoted.value) and SENTINEL in str(keyed.value)
    assert describe_error(quoted.value) == "seed_enabled: value_error"
    assert describe_error(keyed.value) == "?.?: int_parsing"


def _get(url: str) -> int | None:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(url, timeout=2) as response:
            return response.status
    except OSError:
        return None


def test_server_starts_serves_and_stops(
    project: Path, database: Path, tmp_path: Path
) -> None:
    """SEC-017."""
    assert _alembic(project, database, "upgrade", "head").returncode == 0
    port = _free_port()
    base = f"http://127.0.0.1:{port}"
    log = tmp_path / "server.log"

    with log.open("wb") as output:
        process = subprocess.Popen(
            _uvicorn(port),
            cwd=project,
            env=_environment(database, {}),
            stdout=output,
            stderr=subprocess.STDOUT,
        )
        try:
            deadline = time.monotonic() + 60
            while _get(f"{base}/health") != 200:
                assert process.poll() is None and time.monotonic() < deadline
                time.sleep(0.2)
            assert _get(f"{base}/docs") == 200
            assert _get(f"{base}/api/v1/customers") == 200
        finally:
            process.kill()
            process.wait(10)

    deadline = time.monotonic() + 10
    while _is_listening(port) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert not _is_listening(port)
    text = log.read_text(encoding="utf-8", errors="replace")
    assert "Uvicorn running" in text and "Traceback" not in text


def test_application_shutdown_disposes_the_engine(
    database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """SEC-017: the lifespan cleanup is unchanged."""
    disposed: list[Engine] = []
    create = app.bootstrap.create_db_engine

    def tracked(settings: DatabaseSettings) -> Engine:
        engine = create(settings)
        event.listen(engine, "engine_disposed", disposed.append)
        return engine

    monkeypatch.setattr(app.bootstrap, "create_db_engine", tracked)
    settings = Settings(database=DatabaseSettings(url=database_url))

    with TestClient(create_app(settings)):
        assert not disposed

    assert len(disposed) == 1


# Dataset version


def _set_dataset_version(project: Path, version: str) -> None:
    for name in ("customers.json", "products.json", "orders.json"):
        path = project / "config" / "seed" / name
        document = json.loads(path.read_text(encoding="utf-8"))
        document["dataset_version"] = version
        path.write_text(json.dumps(document), encoding="utf-8")


@pytest.mark.parametrize("echo", ["false", "true"])
def test_dataset_version_is_stored_but_not_logged(
    project: Path, database: Path, echo: str
) -> None:
    """SEC-018, SEC-019 and SEC-020."""
    _set_dataset_version(project, SENTINEL)
    assert _alembic(project, database, "upgrade", "head").returncode == 0
    env = _environment(
        database, {"OMA_SEED_ENABLED": "true", "OMA_DATABASE__ECHO": echo}
    )
    seeder = [sys.executable, "-m", "app.seed"]

    first = _process(seeder, project, env)
    second = _process(seeder, project, env)

    for result in (first, second):
        assert result.returncode == 0, result.stderr
        assert SENTINEL not in result.stdout + result.stderr
    assert (
        "Database seeding completed: 20 customers, 30 products, 50 orders, "
        "150 order items." in first.stderr
    )
    assert "Seeding is already recorded (status=COMPLETED); skipping." in second.stderr
    with closing(sqlite3.connect(database)) as connection:
        markers = connection.execute(
            "SELECT status, dataset_version FROM seed_executions"
        ).fetchall()
        customers = connection.execute("SELECT COUNT(*) FROM customers").fetchone()
    assert markers == [("COMPLETED", SENTINEL)]
    assert customers == (20,)


def test_sql_echo_stays_off_and_hides_parameters(database_url: str) -> None:
    """SEC-020: the accepted echo limitation relies on these two."""
    assert DatabaseSettings(url=database_url).echo is False
    for name in ("config/settings.yaml", "compose.yaml"):
        text = (PROJECT_ROOT / name).read_text(encoding="utf-8").lower()
        assert re.search(r'echo: "?false', text), name

    engine = create_db_engine(DatabaseSettings(url=database_url))
    try:
        assert engine.hide_parameters is True
    finally:
        engine.dispose()
