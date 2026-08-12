import os
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import create_engine

from app.config import settings
from app.storage import metadata


config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = metadata


def _database_url() -> str:
    env_url = os.environ.get("MY_LEGAL_DATABASE_URL")
    if env_url is not None:
        return env_url
    if settings.database_url:
        return settings.database_url
    db_path = Path(__file__).resolve().parents[1] / settings.db_path
    return f"sqlite:///{db_path.as_posix()}"


def run_migrations_offline():
    url = config.get_main_option("sqlalchemy.url") or _database_url()
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    url = config.get_main_option("sqlalchemy.url") or _database_url()
    engine = create_engine(url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
