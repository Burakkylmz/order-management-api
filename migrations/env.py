from logging.config import fileConfig

from alembic import context, util

from app.infrastructure.configuration.settings import DatabaseSettings, load_settings
from app.infrastructure.error_reporting import describe_error
from app.infrastructure.persistence.database import create_db_engine
from app.infrastructure.persistence.models import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _database_url() -> str:
    """An explicit ``sqlalchemy.url`` wins (tests use it), else the settings."""
    return config.get_main_option("sqlalchemy.url") or load_settings().database.url


def run_migrations_offline() -> None:
    """Emit SQL without a database connection."""
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run against a database using the application's engine setup.

    Using the same engine factory enforces foreign keys during migrations.
    """
    engine = create_db_engine(DatabaseSettings(url=_database_url()))
    try:
        with engine.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
                render_as_batch=True,
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


def run_migrations() -> None:
    """Run the requested mode. A failure never shows the original message.

    Configuration, URL and database errors can quote submitted values. They are
    replaced by a ``CommandError``, which the alembic command reports as one
    ``FAILED:`` line with a non-zero exit code. ``from None`` keeps the original
    out of a traceback as well.
    """
    try:
        if context.is_offline_mode():
            run_migrations_offline()
        else:
            run_migrations_online()
    except util.CommandError:
        raise  # Alembic's own message, for example an unknown revision
    except Exception as exc:
        raise util.CommandError(
            f"Migration failed [{describe_error(exc)}]. Check the configuration "
            "files, the OMA_ variables and the database."
        ) from None


run_migrations()
