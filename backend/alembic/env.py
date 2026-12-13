from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from app.config import get_settings
from app.models import *  # noqa: F403
from sqlmodel import SQLModel

config = context.config
database_url = get_settings().database_url
config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = SQLModel.metadata


def redacted_database_url() -> str:
    try:
        return str(make_url(database_url).set(password="***"))
    except Exception:
        return "<invalid DATABASE_URL>"


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    try:
        connection_context = connectable.connect()
    except OperationalError as exc:
        raise RuntimeError(
            "Alembic could not connect to PostgreSQL. "
            f"Current DATABASE_URL is {redacted_database_url()}. "
            "Update backend/.env with your real PostgreSQL username/password, "
            "or start the local Docker database with `docker compose up -d postgres` from backend/."
        ) from exc

    with connection_context as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
