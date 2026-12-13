from pathlib import Path

import pytest
from pydantic import ValidationError

from app.infrastructure.configuration.settings import Settings, load_settings
from tests.conftest import PROJECT_ROOT


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty working directory without the real configuration files."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OMA_DATABASE__URL")
    monkeypatch.delenv("OMA_SEED_ENABLED", raising=False)
    (tmp_path / "config").mkdir()
    return tmp_path


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def test_values_come_from_the_yaml_file(project: Path) -> None:
    _write(project / "config" / "settings.yaml", 'database:\n  url: "sqlite:///a.db"\n')

    database = load_settings().database

    assert (database.url, database.echo, database.busy_timeout_ms) == (
        "sqlite:///a.db",
        False,
        5000,
    )


def test_local_file_overrides_the_shared_file_per_key(project: Path) -> None:
    _write(
        project / "config" / "settings.yaml",
        'database:\n  url: "sqlite:///a.db"\n  echo: false\n',
    )
    _write(project / "config" / "settings.local.yaml", "database:\n  echo: true\n")

    database = load_settings().database

    assert (database.url, database.echo) == ("sqlite:///a.db", True)


def test_environment_overrides_the_files(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write(project / "config" / "settings.yaml", 'database:\n  url: "sqlite:///a.db"\n')
    monkeypatch.setenv("OMA_DATABASE__URL", "sqlite:///from_env.db")

    assert load_settings().database.url == "sqlite:///from_env.db"


def test_missing_database_url_fails_at_load_time(project: Path) -> None:
    with pytest.raises(ValidationError):
        Settings()  # type: ignore[call-arg]


def test_invalid_value_fails_at_load_time(project: Path) -> None:
    _write(
        project / "config" / "settings.yaml",
        'database:\n  url: "sqlite:///a.db"\n  busy_timeout_ms: -1\n',
    )

    with pytest.raises(ValidationError):
        load_settings()


_DATABASE = 'database:\n  url: "sqlite:///a.db"\n'


def test_seeding_is_disabled_by_default(project: Path) -> None:
    """CLI-001: both the field default and the shipped file."""
    _write(project / "config" / "settings.yaml", _DATABASE)
    assert load_settings().seed_enabled is False

    shipped = (PROJECT_ROOT / "config" / "settings.yaml").read_text(encoding="utf-8")
    assert "seed_enabled: false" in shipped
    _write(project / "config" / "settings.yaml", shipped)
    assert load_settings().seed_enabled is False


@pytest.mark.parametrize(
    ("value", "in_file", "expected"),
    [("true", "false", True), ("false", "true", False)],
    ids=["CLI-002-enables", "CLI-003-disables"],
)
def test_environment_variable_sets_seeding(
    project: Path,
    monkeypatch: pytest.MonkeyPatch,
    value: str,
    in_file: str,
    expected: bool,
) -> None:
    _write(
        project / "config" / "settings.yaml", f"{_DATABASE}seed_enabled: {in_file}\n"
    )
    monkeypatch.setenv("OMA_SEED_ENABLED", value)

    assert load_settings().seed_enabled is expected


def test_seed_setting_follows_the_source_precedence(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """CLI-015: each step adds a stronger source that says the opposite."""
    shared = project / "config" / "settings.yaml"

    _write(shared, f"{_DATABASE}seed_enabled: true\n")
    assert load_settings().seed_enabled is True
    _write(project / "config" / "settings.local.yaml", "seed_enabled: false\n")
    assert load_settings().seed_enabled is False
    _write(project / ".env", "OMA_SEED_ENABLED=true\n")
    assert load_settings().seed_enabled is True
    monkeypatch.setenv("OMA_SEED_ENABLED", "false")
    assert load_settings().seed_enabled is False
    explicit = Settings(seed_enabled=True)  # type: ignore[call-arg]
    assert explicit.seed_enabled is True
