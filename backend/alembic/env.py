from alembic import context

import app.models  # noqa: F401  (registers the tables)
from app.config import get_config
from app.db import Base, create_engine_for

url = context.config.get_main_option("sqlalchemy.url") or get_config().database_url
engine = create_engine_for(url)

with engine.connect() as connection:
    if engine.dialect.name == "sqlite":
        # Recreating a table would cascade-delete the tables that depend on it.
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=True,  # SQLite can't alter columns without recreating the table
    )
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
