from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import os
import sys

# Add the app directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.core.config import settings

# Import models metadata
target_metadata = None
try:
    from app.infrastructure.database.models import Base
    target_metadata = Base.metadata
    print(f"[alembic.env] Successfully loaded models metadata with {len(target_metadata.tables)} tables")
except Exception as e:
    print(f"[alembic.env] Warning: could not import models.Base: {e}")
    # Don't set to None, create empty metadata for autogenerate to work
    from sqlalchemy import MetaData
    target_metadata = MetaData()

# this is the Alembic Config object
config = context.config
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    # First check if we have valid metadata
    if target_metadata is None or len(target_metadata.tables) == 0:
        print("[alembic.env] Error: No models metadata found. Cannot proceed with autogenerate.")
        print("[alembic.env] Please check your models.py file.")
        raise RuntimeError("No models metadata available for autogenerate")
    
    try:
        connectable = engine_from_config(
            config.get_section(config.config_ini_section, {}),
            prefix="sqlalchemy.",
            poolclass=pool.NullPool,
        )

        with connectable.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
                compare_server_default=True,
            )

            with context.begin_transaction():
                context.run_migrations()
                
    except Exception as e:
        print(f"[alembic.env] Error: could not connect to DB ({e})")
        print("[alembic.env] Please start PostgreSQL or use SQLite for development")
        print("[alembic.env] Run: docker run --name pg-camels -e POSTGRES_USER=camels -e POSTGRES_PASSWORD=camels_2025 -e POSTGRES_DB=camels_db -p 5432:5432 -d postgres:15")
        raise e

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
