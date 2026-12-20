import json

import pytest
from alembic import command
from sqlalchemy import select

from app.db import criar_engine
from app.erros import ErroDominio
from app.modelos import Ativo
from app.servicos import backup
from tests.test_aportes import CHAVE, carteira, confirmar, item  # noqa: F401
from tests.test_carteira import api, atualizar, criar, manual, mercado  # noqa: F401


@pytest.fixture
def banco_vazio(alembic_cfg, tmp_path):
    """Outro banco, migrado e vazio, como numa máquina nova."""
    url = f"sqlite:///{tmp_path / 'novo.db'}"
    alembic_cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(alembic_cfg, "head")
    engine = criar_engine(url)
    yield engine
    engine.dispose()


def sem_data(dados):
    return {**dados, "exportado_em": None}


def test_ida_e_volta_sem_perder_nada(api, carteira, engine, banco_vazio):  # noqa: F811
    confirmar(api, item(carteira["VOO"], "1500.00", "600"), item(carteira["CDB"], "500.00"))
    original = backup.exportar(engine)
    assert len(original["tabelas"]["aportes"]) == 1 and original["esquema"]
    # Passa por texto, como no arquivo.
    backup.restaurar(banco_vazio, json.loads(json.dumps(original)))
    assert sem_data(backup.exportar(banco_vazio)) == sem_data(original)


def test_nao_apaga_dados_sem_pedir(api, carteira, engine, sessao):  # noqa: F811
    copia = backup.exportar(engine)
    with pytest.raises(ErroDominio, match="já tem dados"):
        backup.restaurar(engine, copia)
    api.delete(f"/api/ativos/{carteira['VOO']}")
    backup.restaurar(engine, copia, substituir=True)
    sessao.expire_all()
    assert [a.nome for a in sessao.scalars(select(Ativo).order_by(Ativo.id))] == ["VOO", "CDB"]


def test_recusa_outra_versao_do_banco(engine, banco_vazio):
    copia = backup.exportar(engine) | {"esquema": "antiga"}
    with pytest.raises(ErroDominio, match="outra versão"):
        backup.restaurar(banco_vazio, copia)


def test_falha_no_meio_nao_muda_nada(api, carteira, engine):  # noqa: F811
    copia = backup.exportar(engine)
    copia["tabelas"]["ativos"][1]["categoria_id"] = 999  # chave estrangeira inválida
    with pytest.raises(Exception):
        backup.restaurar(engine, copia, substituir=True)
    assert len(backup.exportar(engine)["tabelas"]["ativos"]) == 2


def test_arquivos_e_rotacao(engine, tmp_path, monkeypatch):
    from datetime import datetime, timedelta, timezone

    segundos = iter(range(100))
    monkeypatch.setattr(
        backup, "agora", lambda: datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=next(segundos))
    )
    criados = [backup.salvar_em_arquivo(engine, tmp_path / "b", manter=2).name for _ in range(4)]
    assert sorted(p.name for p in (tmp_path / "b").iterdir()) == criados[-2:]
    assert backup.ultimo(tmp_path / "b").name == criados[-1]


def test_download_pela_api(api, carteira):  # noqa: F811
    r = api.get("/api/backup")
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    assert len(r.json()["tabelas"]["ativos"]) == 2


def test_arquivos_do_app_instalavel(cliente, tmp_path):
    (tmp_path / "dist" / "manifest.webmanifest").write_text("{}")
    r = cliente.get("/manifest.webmanifest")
    assert r.headers["content-type"].startswith("application/manifest+json")
