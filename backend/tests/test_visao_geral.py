from datetime import date, timedelta
from decimal import Decimal as D

import pytest
from sqlalchemy import func, select

from app import tarefa
from app.dominio.moeda import ZERO, Valor
from app.dominio.rendimento import calcular
from app.modelos import Snapshot
from app.servicos import snapshots
from tests.test_carteira import BRASIL, api, atualizar, criar, edicao, manual, mercado  # noqa: F401

HOJE = date(2026, 3, 10)


@pytest.fixture
def relogio(monkeypatch):
    """Controla o dia do registro sem mexer no instante real dos fluxos."""
    dia = [HOJE]
    monkeypatch.setattr(snapshots, "hoje", lambda: dia[0])

    def ir_para(novo):
        dia[0] = novo

    return ir_para


def visao(api):  # noqa: F811
    resposta = api.get("/api/visao-geral")
    assert resposta.status_code == 200, resposta.text
    return resposta.json()


def rendimento(api, periodo):  # noqa: F811
    v = visao(api)["variacoes"][periodo]
    return v["rendimento"]["brl"], v["percentual"]["brl"], v["crescimento"]["brl"]


# Cálculo


def v(brl, usd="0"):
    return Valor(D(brl), D(usd))


def test_calculo_desconta_aportes_e_resgates():
    assert calcular(v("1600"), v("1000"), v("500")).rendimento.brl == 100
    assert calcular(v("1600"), v("1000"), v("500")).percentual_brl == D("6.67")
    assert calcular(v("850"), v("1000"), v("-200")).rendimento.brl == 50
    # O resgate não diminui a base: os 1000 estavam aplicados.
    assert calcular(v("850"), v("1000"), v("-200")).percentual_brl == D("5.00")


def test_calculo_sem_base_ou_sem_cambio():
    assert calcular(ZERO, ZERO, ZERO).percentual_brl is None
    sem_cambio = calcular(Valor(D(10), None), ZERO, v("10"))
    assert sem_cambio.rendimento == Valor(D(0), None) and sem_cambio.percentual_usd is None


# Snapshots


def test_um_snapshot_por_dia_sempre_atualizado(api, sessao, provedor, relogio):  # noqa: F811
    atualizar(api)
    assert visao(api)["evolucao"] == []  # carteira vazia não inicia o histórico
    criar(api, mercado())
    provedor.definir("VOO", "700")
    atualizar(api, forcar=True)
    relogio(HOJE + timedelta(days=1))
    atualizar(api, forcar=True)
    assert visao(api)["evolucao"] == [
        {"data": "2026-03-10", "brl": "7000.00", "usd": "1400.00"},
        {"data": "2026-03-11", "brl": "7000.00", "usd": "1400.00"},
    ]
    snapshot = sessao.scalar(select(Snapshot))
    assert {c.categoria_id: c.total_brl for c in snapshot.categorias} == {1: 7000, 2: 0, 3: 0, 4: 0}


def test_sem_cambio_nao_ha_snapshot(api, provedor):  # noqa: F811
    provedor.fora_do_ar = True
    criar(api, manual())
    atualizar(api)
    corpo = visao(api)
    assert corpo["evolucao"] == []
    assert corpo["variacoes"]["inicio"]["rendimento"] == {"brl": None, "usd": None}


def test_snapshot_incompleto_e_marcado(api, sessao, provedor):  # noqa: F811
    atualizar(api)
    provedor.fora_do_ar = True
    criar(api, mercado())
    assert sessao.scalar(select(Snapshot)).incompleto


# Rendimento


def test_cadastro_nao_e_rendimento(api, relogio):  # noqa: F811
    atualizar(api)
    criar(api, mercado())
    for periodo in ("dia", "mes", "inicio"):
        assert rendimento(api, periodo) == ("0.00", "0.00", "6000.00")


def test_preco_rende_e_aporte_nao(api, provedor, relogio):  # noqa: F811
    atualizar(api)
    ativo = criar(api, mercado())
    relogio(HOJE + timedelta(days=1))
    provedor.definir("VOO", "660")
    atualizar(api, forcar=True)
    assert rendimento(api, "dia") == ("600.00", "10.00", "600.00")
    api.put(f"/api/ativos/{ativo}", json=edicao(mercado(quantidade="3")))
    assert rendimento(api, "dia") == ("600.00", "6.45", "3900.00")
    assert rendimento(api, "inicio") == ("600.00", "6.45", "9900.00")


def test_alteracao_depois_do_ultimo_registro_do_dia(api, relogio):  # noqa: F811
    """O fluxo do mesmo dia da base não pode sumir nem contar duas vezes."""
    atualizar(api)
    ativo = criar(api, manual())
    api.post(f"/api/ativos/{ativo}/valores", json={"valor": "5000", "movimentacao": True})
    relogio(HOJE + timedelta(days=1))
    atualizar(api, forcar=True)
    assert rendimento(api, "dia") == ("0.00", "0.00", "0.00")
    api.post(f"/api/ativos/{ativo}/valores", json={"valor": "5050"})
    assert rendimento(api, "dia") == ("50.00", "1.00", "50.00")


def test_remover_ativo_nao_e_prejuizo(api, relogio):  # noqa: F811
    atualizar(api)
    criar(api, manual())
    ativo = criar(api, mercado())
    relogio(HOJE + timedelta(days=1))
    api.delete(f"/api/ativos/{ativo}")
    assert rendimento(api, "dia") == ("0.00", "0.00", "-6000.00")
    assert rendimento(api, "inicio")[0] == "0.00"


def test_desfazer_aporte_no_dia_seguinte_nao_e_prejuizo(api, relogio):  # noqa: F811
    atualizar(api)
    url = f"/api/ativos/{criar(api, manual())}/valores"
    api.post(url, json={"valor": "4500", "movimentacao": True})
    relogio(HOJE + timedelta(days=1))
    api.delete(f"{url}/{api.get(url).json()[0]['id']}")
    assert rendimento(api, "dia")[0] == rendimento(api, "inicio")[0] == "0.00"


def test_mes_compara_com_o_fim_do_mes_anterior(api, provedor, relogio):  # noqa: F811
    atualizar(api)
    relogio(date(2026, 2, 27))
    criar(api, mercado())
    for dia, preco in [(date(2026, 3, 2), "630"), (date(2026, 3, 10), "660")]:
        relogio(dia)
        provedor.definir("VOO", preco)
        atualizar(api, forcar=True)
    corpo = visao(api)["variacoes"]
    assert (corpo["mes"]["desde"], corpo["mes"]["rendimento"]["brl"]) == ("2026-02-27", "600.00")
    assert (corpo["dia"]["desde"], corpo["dia"]["rendimento"]["brl"]) == ("2026-03-02", "300.00")


def test_rendimento_em_reais_inclui_o_cambio(api, provedor, relogio):  # noqa: F811
    atualizar(api)
    criar(api, mercado())
    relogio(HOJE + timedelta(days=1))
    provedor.definir_cambio("5.50")
    atualizar(api, forcar=True)
    assert visao(api)["variacoes"]["dia"]["rendimento"] == {"brl": "600.00", "usd": "0.00"}


# Resumos


def test_desvio_das_metas(api):  # noqa: F811
    assert [c["desvio"] for c in visao(api)["categorias"]] == [None] * 4
    atualizar(api)
    criar(api, mercado())
    criar(api, manual())
    assert [c["desvio"] for c in visao(api)["categorias"]] == ["25.00", "-20.00", "-5.00", "0.00"]


def test_altas_e_baixas_so_com_posicao(api, provedor):  # noqa: F811
    provedor.definir("VOO", "110", anterior="100")
    provedor.definir("IVV", "95", anterior="100")
    provedor.definir("QQQ", "200", anterior="100")
    provedor.definir("PETR4.SA", "40", "BRL", anterior="40")
    criar(api, mercado())
    criar(api, mercado(nome="IVV", ticker="IVV"))
    criar(api, mercado(nome="QQQ", ticker="QQQ", quantidade="0", ativo_em_watchlist=True))
    criar(api, mercado(nome="Petro", ticker="PETR4", categoria_id=BRASIL, subtipo="acao"))
    corpo = visao(api)
    assert [(i["nome"], i["percentual"]) for i in corpo["altas"]] == [("VOO", "10.00")]
    assert [(i["nome"], i["percentual"]) for i in corpo["baixas"]] == [("IVV", "-5.00")]


def test_tags_somam_o_total_mesmo_com_ativo_em_duas(api):  # noqa: F811
    atualizar(api)
    a, b = (api.post("/api/tags", json={"nome": n}).json()["id"] for n in ("XP", "Inter"))
    criar(api, manual(valor_atual_manual="100.01", tag_ids=[a, b]))
    criar(api, manual(nome="Sem tag", valor_atual_manual="99.99"))
    tags = visao(api)["tags"]
    assert tags[-1]["tag"] is None and tags[-1]["total"]["brl"] == "99.99"
    assert sum(D(t["total"]["brl"]) for t in tags) == D(200)


# Tarefa periódica


def test_tarefa_registra_e_sobrevive_a_falhas(api, sessao, provedor, engine, monkeypatch):  # noqa: F811
    from sqlalchemy.orm import sessionmaker

    criar(api, mercado())
    monkeypatch.setattr(tarefa, "fabrica_sessoes", lambda: sessionmaker(engine))
    monkeypatch.setattr(tarefa, "obter_provedor", lambda: provedor)
    tarefa._executar()
    assert sessao.scalar(select(func.count()).select_from(Snapshot)) == 1
    monkeypatch.setattr(tarefa, "obter_provedor", lambda: None)
    sessao.delete(sessao.scalar(select(Snapshot)))
    sessao.commit()
    tarefa._executar()  # provedor quebrado: registra no log, sem derrubar o servidor
