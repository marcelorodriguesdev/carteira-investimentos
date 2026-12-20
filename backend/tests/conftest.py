from pathlib import Path

import pytest
from alembic.config import Config as ConfigAlembic
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from alembic import command
from app.config import Config
from app.db import criar_engine, obter_sessao
from app.main import criar_app
from app.mercado import obter_provedor
from app.mercado.falso import ProvedorFalso

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture
def alembic_cfg(tmp_path):
    cfg = ConfigAlembic(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{tmp_path / 'teste.db'}")
    return cfg


@pytest.fixture
def engine(alembic_cfg):
    """Banco criado pelas migrações reais, não por create_all."""
    command.upgrade(alembic_cfg, "head")
    engine = criar_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    yield engine
    engine.dispose()


@pytest.fixture
def sessao(engine):
    with Session(engine, expire_on_commit=False) as sessao:
        yield sessao


@pytest.fixture
def provedor():
    return ProvedorFalso()


@pytest.fixture
def cliente(engine, tmp_path, provedor):
    front = tmp_path / "dist"
    (front / "assets").mkdir(parents=True)
    (front / "index.html").write_text("<h1>front</h1>")
    (front / "assets" / "a.js").write_text("1")
    app = criar_app(Config(_env_file=None, pasta_front=front, registro_diario=False))
    fabrica = sessionmaker(engine)

    def sessao_teste():
        with fabrica() as s:
            yield s

    app.dependency_overrides[obter_sessao] = sessao_teste
    app.dependency_overrides[obter_provedor] = lambda: provedor
    with TestClient(app, base_url="http://localhost") as cliente:
        yield cliente
