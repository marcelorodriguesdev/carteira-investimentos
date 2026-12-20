from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.modelos import Ativo, Cotacao, Fluxo
from app.tipos import agora
from scripts.seed import semear_categorias

STOCKS, RENDA_FIXA, CRIPTO, BRASIL = 1, 2, 3, 4


@pytest.fixture
def api(cliente, sessao, provedor):
    semear_categorias(sessao)
    sessao.commit()
    provedor.definir_cambio("5.00")
    provedor.definir("VOO", "600")
    provedor.definir("PETR4.SA", "40", "BRL")
    return cliente


def mercado(**extra):
    return {
        "categoria_id": STOCKS, "nome": "VOO", "ticker": "VOO", "subtipo": "etf",
        "modo_preco": "mercado", "quantidade": "2",
    } | extra


def manual(**extra):
    return {
        "categoria_id": RENDA_FIXA, "nome": "CDB", "subtipo": "renda_fixa",
        "modo_preco": "manual", "valor_atual_manual": "4000.00",
    } | extra


def edicao(novo, **extra):
    return {k: v for k, v in novo.items() if k not in ("modo_preco", "valor_atual_manual")} | extra


def criar(api, dados):
    resposta = api.post("/api/ativos", json=dados)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()["id"]


def atualizar(api, forcar=False):
    resposta = api.post(f"/api/cotacoes/atualizar?forcar={str(forcar).lower()}")
    assert resposta.status_code == 200, resposta.text
    return resposta.json()


def envelhecer(sessao, **tempo):
    for cotacao in sessao.scalars(select(Cotacao)):
        cotacao.atualizado_em = agora() - timedelta(**tempo)
    sessao.commit()


def lista_fluxos(sessao):
    sessao.expire_all()
    return [(f.tipo.value, f.valor_brl, f.valor_usd) for f in sessao.scalars(select(Fluxo).order_by(Fluxo.id))]


# Valores


def test_carteira_nas_duas_moedas(api):
    criar(api, mercado())
    criar(api, manual())
    atualizar(api)
    corpo = api.get("/api/carteira").json()
    assert corpo["total"] == {"brl": "10000.00", "usd": "2000.00"}
    assert [c["percentual"] for c in corpo["categorias"]] == ["60.00", "40.00", "0.00", "0.00"]
    cdb, voo = corpo["linhas"]
    assert voo["valor"] == {"brl": "6000.00", "usd": "1200.00"}
    assert (voo["percentual_categoria"], voo["percentual_carteira"]) == ("100.00", "60.00")
    assert voo["preco"]["origem"] == "yahoo" and not voo["preco"]["atrasado"]
    assert cdb["preco"] is None and cdb["valor"]["usd"] == "800.00"


def test_carteira_vazia(api):
    corpo = api.get("/api/carteira").json()
    assert corpo["total"] == {"brl": "0.00", "usd": "0.00"}
    assert corpo["cambio"] is None and corpo["linhas"] == []


def test_ativo_sem_preco_fica_fora_do_total_e_e_avisado(api, provedor):
    provedor.fora_do_ar = True
    criar(api, mercado())
    criar(api, manual())
    corpo = api.get("/api/carteira").json()
    assert corpo["sem_preco"] == 1
    assert corpo["total"] == {"brl": "4000.00", "usd": None}
    assert corpo["linhas"][1]["valor"] is None


def test_preco_manual_vale_ate_ser_removido(api):
    dados = mercado(preco_manual="500.5")
    ativo = criar(api, dados)
    atualizar(api)
    linha = api.get("/api/carteira").json()["linhas"][0]
    assert linha["preco"]["origem"] == "manual" and linha["valor"]["usd"] == "1001.00"
    assert api.put(f"/api/ativos/{ativo}", json=edicao(mercado())).status_code == 200
    assert api.get("/api/carteira").json()["linhas"][0]["valor"]["usd"] == "1200.00"


# Cache


def test_cache_de_15_minutos(api, sessao, provedor):
    criar(api, mercado())
    atualizar(api)
    provedor.pedidos.clear()
    atualizar(api)
    assert provedor.pedidos == [[]]
    atualizar(api, forcar=True)
    assert provedor.pedidos[-1] == ["BRL=X", "VOO"]
    envelhecer(sessao, minutes=16)
    atualizar(api)
    assert provedor.pedidos[-1] == ["BRL=X", "VOO"]


def test_yahoo_fora_do_ar_mantem_o_ultimo_preco(api, sessao, provedor):
    criar(api, mercado())
    atualizar(api)
    envelhecer(sessao, hours=2)
    provedor.fora_do_ar = True
    falhas = atualizar(api)["falhas"]
    assert {f["ticker"]: f["motivo"] for f in falhas} == {"BRL=X": "indisponivel", "VOO": "indisponivel"}
    corpo = api.get("/api/carteira").json()
    assert corpo["total"]["brl"] == "6000.00"
    assert corpo["linhas"][0]["preco"]["atrasado"] and corpo["cambio"]["atrasado"]


# Validação do ticker


def test_consulta_ticker(api, provedor):
    resposta = api.get("/api/mercado/ticker", params={"ticker": "petr4", "categoria_id": BRASIL})
    assert (resposta.json()["ticker"], resposta.json()["nome"]) == ("PETR4.SA", "Nome PETR4.SA")
    url = "/api/mercado/ticker"
    assert api.get(url, params={"ticker": "nada", "categoria_id": STOCKS}).status_code == 404
    errada = api.get(url, params={"ticker": "petr4.sa", "categoria_id": STOCKS})
    assert errada.status_code == 422 and "BRL" in errada.json()["detail"]
    provedor.fora_do_ar = True
    assert api.get(url, params={"ticker": "VOO", "categoria_id": STOCKS}).status_code == 503


def test_cadastro_exige_ticker_conhecido(api):
    assert api.post("/api/ativos", json=mercado(ticker="NADA")).status_code == 404
    assert api.post("/api/ativos", json=mercado(ticker="PETR4.SA")).status_code == 422
    assert api.get("/api/ativos").json() == []
    criar(api, mercado(ticker="NADA", preco_manual="10"))


def test_moeda_que_o_app_nao_usa(api, provedor):
    provedor.definir("VOD.L", "123", "GBp")
    assert api.post("/api/ativos", json=mercado(ticker="VOD.L")).status_code == 422


def test_nao_troca_posicao_para_ticker_sem_preco(api, provedor):
    ativo = criar(api, mercado())
    provedor.fora_do_ar = True
    assert api.put(f"/api/ativos/{ativo}", json=edicao(mercado(ticker="IVV"))).status_code == 503
    assert api.get("/api/ativos").json()[0]["ticker"] == "VOO"


def test_nao_remove_preco_manual_sem_cotacao(api, provedor):
    ativo = criar(api, mercado(ticker="NADA", preco_manual="10"))
    assert api.put(f"/api/ativos/{ativo}", json=edicao(mercado(ticker="NADA"))).status_code == 409


# Fluxos


def test_cadastro_gera_fluxo_quando_houver_preco_e_cambio(api, sessao):
    criar(api, mercado())
    criar(api, mercado(nome="Só olhando", ticker="PETR4", categoria_id=BRASIL, subtipo="acao", quantidade="0"))
    assert lista_fluxos(sessao) == []  # ainda sem câmbio
    atualizar(api)
    atualizar(api, forcar=True)
    assert lista_fluxos(sessao) == [("cadastro", Decimal(6000), Decimal(1200))]


def test_so_mudanca_de_posicao_vira_fluxo(api, sessao, provedor):
    atualizar(api)
    ativo = criar(api, mercado())
    url = f"/api/ativos/{ativo}"
    provedor.definir("VOO", "700")
    atualizar(api, forcar=True)
    api.put(url, json=edicao(mercado(nome="Outro nome", preco_manual="650")))
    api.put(url, json=edicao(mercado()))
    assert len(lista_fluxos(sessao)) == 1
    api.put(url, json=edicao(mercado(quantidade="3")))
    api.put(url, json=edicao(mercado(quantidade="1")))
    assert lista_fluxos(sessao)[1:] == [
        ("ajuste", Decimal(3500), Decimal(700)), ("ajuste", Decimal(-7000), Decimal(-1400)),
    ]


def test_troca_de_ticker_compensa_a_diferenca(api, sessao, provedor):
    atualizar(api)
    provedor.definir("IVV", "610")
    ativo = criar(api, mercado())
    api.put(f"/api/ativos/{ativo}", json=edicao(mercado(ticker="IVV")))
    assert lista_fluxos(sessao)[-1] == ("ajuste", Decimal(100), Decimal(20))


def test_remocao_arquiva_e_zera_os_fluxos(api, sessao):
    atualizar(api)
    ativo = criar(api, mercado())
    assert api.delete(f"/api/ativos/{ativo}").json() == {"resultado": "arquivado"}
    assert sum(f[1] for f in lista_fluxos(sessao)) == 0
    assert api.get("/api/carteira").json()["linhas"] == []
    assert sessao.get(Ativo, ativo).arquivado_em


def test_fluxos_do_valor_manual(api, sessao):
    atualizar(api)
    url = f"/api/ativos/{criar(api, manual())}/valores"
    api.post(url, json={"valor": "4100"})
    api.post(url, json={"valor": "4600", "movimentacao": True})
    api.post(url, json={"valor": "4500", "movimentacao": True})
    api.delete(f"{url}/{api.get(url).json()[0]['id']}")
    assert [(t, brl) for t, brl, _ in lista_fluxos(sessao)] == [
        ("cadastro", 4000), ("aporte", 500), ("resgate", -100), ("ajuste", 100),
    ]


def test_valores_no_limite_nao_quebram(api, provedor):
    atualizar(api)
    criar(api, mercado(quantidade="10000000000", preco_manual="10000000"))
    assert api.get("/api/carteira").json()["total"]["usd"] == "100000000000000000.00"
