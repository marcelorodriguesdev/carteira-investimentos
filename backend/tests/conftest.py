from pathlib import Path

import pytest
from alembic.config import Config as ConfigAlembic
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from alembic import command
from app.config import Config
from app.db import create_engine_for, get_session
from app.main import create_app
from app.market import get_provider
from app.market.fake import FakeProvider

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture
def alembic_cfg(tmp_path):
    cfg = ConfigAlembic(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{tmp_path / 'teste.db'}")
    return cfg


@pytest.fixture
def engine(alembic_cfg):
    """Database created by the real migrations, not by create_all."""
    command.upgrade(alembic_cfg, "head")
    engine = create_engine_for(alembic_cfg.get_main_option("sqlalchemy.url"))
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    with Session(engine, expire_on_commit=False) as session:
        yield session


@pytest.fixture
def provider():
    return FakeProvider()


@pytest.fixture
def client(engine, tmp_path, provider):
    frontend = tmp_path / "dist"
    (frontend / "assets").mkdir(parents=True)
    (frontend / "index.html").write_text("<h1>front</h1>")
    (frontend / "assets" / "a.js").write_text("1")
    app = create_app(Config(_env_file=None, frontend_dir=frontend, daily_snapshot=False))
    factory = sessionmaker(engine)

    def test_session():
        with factory() as s:
            yield s

    app.dependency_overrides[get_session] = test_session
    app.dependency_overrides[get_provider] = lambda: provider
    with TestClient(app, base_url="http://localhost") as client:
        yield client
