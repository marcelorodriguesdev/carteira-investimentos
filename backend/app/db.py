from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, MetaData, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import obter_config


class Base(DeclarativeBase):
    # Nomes fixos permitem alterar constraints em migrações futuras.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


def criar_engine(url: str) -> Engine:
    engine = create_engine(url)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def configurar(conexao, _):
            conexao.execute("PRAGMA foreign_keys=ON")
            conexao.execute("PRAGMA journal_mode=WAL")
            conexao.execute("PRAGMA busy_timeout=5000")

    return engine


@lru_cache
def fabrica_sessoes() -> sessionmaker[Session]:
    return sessionmaker(criar_engine(obter_config().database_url), expire_on_commit=False)


def obter_sessao() -> Iterator[Session]:
    with fabrica_sessoes()() as sessao:
        yield sessao
