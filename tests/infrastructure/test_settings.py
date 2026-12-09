from pathlib import Path

import pytest
from pydantic import ValidationError

from app.infrastructure.configuration.settings import Settings, load_settings


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty working directory without the real configuration files."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OMA_DATABASE__URL")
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
