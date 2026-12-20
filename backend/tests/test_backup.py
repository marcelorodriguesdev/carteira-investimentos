import json

import pytest
from alembic import command
from sqlalchemy import select

from app.db import create_engine_for
from app.errors import DomainError
from app.models import Asset
from app.services import backup
from tests.test_contributions import KEY, portfolio, confirm, item  # noqa: F401
from tests.test_portfolio import api, refresh, create, manual, market  # noqa: F401


@pytest.fixture
def empty_database(alembic_cfg, tmp_path):
    """Another database, migrated and empty, as on a new machine."""
    url = f"sqlite:///{tmp_path / 'novo.db'}"
    alembic_cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(alembic_cfg, "head")
    engine = create_engine_for(url)
    yield engine
    engine.dispose()


def without_timestamp(data):
    return {**data, "exportado_em": None}


def test_round_trip_loses_nothing(api, portfolio, engine, empty_database):  # noqa: F811
    confirm(api, item(portfolio["VOO"], "1500.00", "600"), item(portfolio["CDB"], "500.00"))
    original = backup.export(engine)
    assert len(original["tables"]["contributions"]) == 1 and original["esquema"]
    # Goes through text, as in the file.
    backup.restore(empty_database, json.loads(json.dumps(original)))
    assert without_timestamp(backup.export(empty_database)) == without_timestamp(original)


def test_does_not_erase_data_without_asking(api, portfolio, engine, session):  # noqa: F811
    snapshot_copy = backup.export(engine)
    with pytest.raises(DomainError, match="já tem dados"):
        backup.restore(engine, snapshot_copy)
    api.delete(f"/api/assets/{portfolio['VOO']}")
    backup.restore(engine, snapshot_copy, replace_data=True)
    session.expire_all()
    assert [a.name for a in session.scalars(select(Asset).order_by(Asset.id))] == ["VOO", "CDB"]


def test_rejects_other_schema_version(engine, empty_database):
    snapshot_copy = backup.export(engine) | {"esquema": "antiga"}
    with pytest.raises(DomainError, match="outra versão"):
        backup.restore(empty_database, snapshot_copy)


def test_failure_midway_changes_nothing(api, portfolio, engine):  # noqa: F811
    snapshot_copy = backup.export(engine)
    snapshot_copy["tables"]["assets"][1]["category_id"] = 999  # invalid foreign key
    with pytest.raises(Exception):
        backup.restore(engine, snapshot_copy, replace_data=True)
    assert len(backup.export(engine)["tables"]["assets"]) == 2


def test_files_and_rotation(engine, tmp_path, monkeypatch):
    from datetime import datetime, timedelta, timezone

    seconds = iter(range(100))
    monkeypatch.setattr(
        backup, "now", lambda: datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=next(seconds))
    )
    created = [backup.save_to_file(engine, tmp_path / "b", keep=2).name for _ in range(4)]
    assert sorted(p.name for p in (tmp_path / "b").iterdir()) == created[-2:]
    assert backup.last(tmp_path / "b").name == created[-1]


def test_download_through_api(api, portfolio):  # noqa: F811
    r = api.get("/api/backup")
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    assert len(r.json()["tables"]["assets"]) == 2


def test_installable_app_files(client, tmp_path):
    (tmp_path / "dist" / "manifest.webmanifest").write_text("{}")
    r = client.get("/manifest.webmanifest")
    assert r.headers["content-type"].startswith("application/manifest+json")
