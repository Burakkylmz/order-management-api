"""Application settings: YAML files with environment overrides (DEC-035).

Precedence, highest first: explicit arguments, environment variables, ``.env``,
``config/settings.local.yaml``, ``config/settings.yaml``. Paths are relative to
the working directory, which is the project root. Invalid or missing required
values raise ``pydantic.ValidationError`` so startup fails early.

Environment variables use the ``OMA_`` prefix and ``__`` for nesting, for
example ``OMA_DATABASE__URL``. This naming is provisional until the
configuration contract is finalized.
"""

from pathlib import Path

from pydantic import BaseModel, Field
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    YamlConfigSettingsSource,
)

CONFIG_FILE = Path("config/settings.yaml")
LOCAL_CONFIG_FILE = Path("config/settings.local.yaml")


class DatabaseSettings(BaseModel):
    url: str
    echo: bool = False
    busy_timeout_ms: int = Field(default=5000, ge=0)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="OMA_",
        env_nested_delimiter="__",
        env_file=".env",
        extra="ignore",
    )

    database: DatabaseSettings
    seed_enabled: bool = False

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            YamlConfigSettingsSource(settings_cls, yaml_file=LOCAL_CONFIG_FILE),
            YamlConfigSettingsSource(settings_cls, yaml_file=CONFIG_FILE),
        )


def load_settings() -> Settings:
    """Load and validate the effective settings."""
    return Settings()  # type: ignore[call-arg]  # `database` comes from the sources
