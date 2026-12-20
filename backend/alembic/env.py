from alembic import context

import app.modelos  # noqa: F401  (registra as tabelas)
from app.config import obter_config
from app.db import Base, criar_engine

url = context.config.get_main_option("sqlalchemy.url") or obter_config().database_url
engine = criar_engine(url)

with engine.connect() as conexao:
    if engine.dialect.name == "sqlite":
        # Recriar uma tabela apagaria em cascata as que dependem dela.
        conexao.exec_driver_sql("PRAGMA foreign_keys=OFF")
        conexao.commit()
    context.configure(
        connection=conexao,
        target_metadata=Base.metadata,
        render_as_batch=True,  # o SQLite não altera colunas sem recriar a tabela
    )
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
