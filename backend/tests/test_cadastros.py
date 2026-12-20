from decimal import Decimal

import pytest

from app.modelos import Aporte, AporteItem, Ativo
from scripts.seed import semear_categorias


@pytest.fixture
def api(cliente, sessao, provedor):
    for ticker, moeda in [("AAPL", "USD"), ("BRK-B", "USD"), ("BTC-USD", "USD"), ("PETR4.SA", "BRL"), ("HGLG11.SA", "BRL")]:
        provedor.definir(ticker, "10", moeda)
    semear_categorias(sessao)
    sessao.commit()
    return cliente


STOCKS, RENDA_FIXA, CRIPTO, BRASIL = 1, 2, 3, 4


def mercado(**extra):
    return {
        "categoria_id": STOCKS, "nome": "Apple", "ticker": "aapl", "subtipo": "acao",
        "modo_preco": "mercado", "quantidade": "1.5",
    } | extra


def manual(**extra):
    return {
        "categoria_id": RENDA_FIXA, "nome": "CDB", "subtipo": "renda_fixa",
        "modo_preco": "manual", "valor_atual_manual": "1000.00",
    } | extra


def edicao(novo, **extra):
    return {k: v for k, v in novo.items() if k not in ("modo_preco", "valor_atual_manual")} | extra


def criar(api, dados):
    resposta = api.post("/api/ativos", json=dados)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


# Metas


def metas(*valores):
    return [{"categoria_id": i, "meta_percentual": v} for i, v in enumerate(valores, 1)]


def test_salva_metas(api):
    assert api.put("/api/categorias/metas", json=metas("33.33", "33.33", "33.34", "0")).status_code == 200
    assert [c["meta_percentual"] for c in api.get("/api/categorias").json()] == ["33.33", "33.33", "33.34", "0.00"]


@pytest.mark.parametrize(
    "corpo",
    [
        metas("50", "49.99", "0", "0"),
        metas("50", "50"),
        metas("50", "50", "0", "0") + metas("50"),
        metas("110", "-10", "0", "0"),
        metas(50.5, 49.5, "0", "0"),
        metas("33.333", "66.667", "0", "0"),
    ],
)
def test_recusa_metas_invalidas_sem_alterar_nada(api, corpo):
    assert api.put("/api/categorias/metas", json=corpo).status_code == 422
    assert [c["meta_percentual"] for c in api.get("/api/categorias").json()] == ["35.00", "60.00", "5.00", "0.00"]


# Ativos


def test_cria_ativo_de_mercado(api):
    ativo = criar(api, mercado())
    assert (ativo["ticker"], ativo["moeda"], Decimal(ativo["quantidade"])) == ("AAPL", "USD", Decimal("1.5"))


@pytest.mark.parametrize(
    "categoria,subtipo,digitado,esperado",
    [
        (BRASIL, "acao", "petr4", "PETR4.SA"),
        (BRASIL, "fii", "HGLG11.SA", "HGLG11.SA"),
        (CRIPTO, "cripto", "btc", "BTC-USD"),
        (STOCKS, "acao", "brk-b", "BRK-B"),
    ],
)
def test_completa_o_ticker(api, categoria, subtipo, digitado, esperado):
    ativo = criar(api, mercado(categoria_id=categoria, subtipo=subtipo, ticker=digitado))
    assert ativo["ticker"] == esperado


@pytest.mark.parametrize(
    "dados,status",
    [
        (mercado(ticker=None), 422),
        (mercado(subtipo="cripto"), 422),
        (mercado(categoria_id=RENDA_FIXA, subtipo="renda_fixa"), 422),
        (mercado(categoria_id=99), 404),
        (mercado(tag_ids=[99]), 404),
        (mercado(ativo_em_watchlist=True), 422),
        (mercado(quantidade="-1"), 422),
        (mercado(quantidade=1.5), 422),
        (mercado(nota="11"), 422),
        (mercado(nome="  "), 422),
        (mercado(valor_atual_manual="1"), 422),
        (manual(valor_atual_manual=None), 422),
        (manual(valor_atual_manual="1.001"), 422),
        (manual(valor_atual_manual="1" * 25), 422),
        (manual(ticker="X"), 422),
        (manual(ativo_em_watchlist=True), 422),
    ],
)
def test_recusa_ativo_invalido(api, dados, status):
    resposta = api.post("/api/ativos", json=dados)
    assert resposta.status_code == status
    assert isinstance(resposta.json()["detail"], str)
    assert api.get("/api/ativos").json() == []


def test_recusa_ticker_repetido(api):
    criar(api, mercado())
    resposta = api.post("/api/ativos", json=mercado(nome="Outra", ticker="AAPL"))
    assert resposta.status_code == 409
    assert "Apple" in resposta.json()["detail"]


def test_edita_ativo(api):
    ativo = criar(api, mercado())
    url = f"/api/ativos/{ativo['id']}"
    resposta = api.put(url, json=edicao(mercado(), nome="Apple Inc.", quantidade="2", nota="8"))
    assert resposta.status_code == 200
    assert (resposta.json()["nome"], resposta.json()["nota"]) == ("Apple Inc.", "8.00")


def test_edicao_invalida_nao_grava_parte(api):
    ativo = criar(api, mercado())
    url = f"/api/ativos/{ativo['id']}"
    # Outra moeda: a quantidade mudaria de significado.
    assert api.put(url, json=edicao(mercado(categoria_id=BRASIL, nome="Z"))).status_code == 422
    assert api.put(url, json=edicao(mercado(nome="Z", tag_ids=[99]))).status_code == 404
    assert api.get("/api/ativos").json() == [ativo]


def test_watchlist_aceita_ativo_sem_posicao(api):
    assert criar(api, mercado(quantidade="0", ativo_em_watchlist=True))["ativo_em_watchlist"]


def test_remove_ativo_sem_historico(api, sessao):
    ativo = criar(api, manual())
    assert api.delete(f"/api/ativos/{ativo['id']}").json() == {"resultado": "apagado"}
    assert sessao.get(Ativo, ativo["id"]) is None
    assert api.delete(f"/api/ativos/{ativo['id']}").status_code == 404


def test_arquiva_ativo_com_aporte_e_libera_o_ticker(api, sessao):
    ativo = criar(api, mercado())
    um = Decimal(1)
    sessao.add(
        Aporte(
            chave_idempotencia="a", hash_conteudo="b", valor_total_brl=um, cambio_usado=um,
            itens=[AporteItem(ativo_id=ativo["id"], valor_brl=um, valor_nativo=um)],
        )
    )
    sessao.commit()
    assert api.delete(f"/api/ativos/{ativo['id']}").json() == {"resultado": "arquivado"}
    assert api.get("/api/ativos").json() == []
    assert sessao.get(Ativo, ativo["id"]).arquivado_em is not None
    criar(api, mercado())


# Valores manuais


def test_historico_de_valores(api):
    url = f"/api/ativos/{criar(api, manual())['id']}/valores"
    for valor, movimentacao in [("1010", False), ("1510", True), ("1400", True), ("1390", False)]:
        assert api.post(url, json={"valor": valor, "movimentacao": movimentacao}).status_code == 201
    assert [(v["valor"], v["origem"]) for v in api.get(url).json()] == [
        ("1390.00", "rendimento"), ("1400.00", "resgate"), ("1510.00", "aporte"),
        ("1010.00", "rendimento"), ("1000.00", "cadastro"),
    ]
    assert api.get("/api/ativos").json()[0]["valor_atual_manual"] == "1390.00"


def test_movimentacao_exige_mudanca(api):
    url = f"/api/ativos/{criar(api, manual())['id']}/valores"
    assert api.post(url, json={"valor": "1000", "movimentacao": True}).status_code == 422
    assert api.post(url, json={"valor": "1000"}).status_code == 201


def test_desfaz_so_a_ultima_atualizacao(api):
    url = f"/api/ativos/{criar(api, manual())['id']}/valores"
    api.post(url, json={"valor": "1100"})
    ultimo, cadastro = api.get(url).json()
    assert api.delete(f"{url}/{cadastro['id']}").status_code == 409
    assert api.delete(f"{url}/{ultimo['id']}").json()["valor_atual_manual"] == "1000.00"
    assert api.delete(f"{url}/{ultimo['id']}").status_code == 409  # clique duplo
    assert api.delete(f"{url}/{cadastro['id']}").status_code == 409


def test_valor_manual_nao_vale_para_ativo_de_mercado(api):
    url = f"/api/ativos/{criar(api, mercado())['id']}/valores"
    assert api.post(url, json={"valor": "1"}).status_code == 422


def test_atualizar_valor_tira_da_watchlist(api):
    ativo = criar(api, manual(valor_atual_manual="0", ativo_em_watchlist=True))
    resposta = api.post(f"/api/ativos/{ativo['id']}/valores", json={"valor": "10", "movimentacao": True})
    assert resposta.json()["ativo_em_watchlist"] is False


# Tags


def test_ciclo_de_tags(api):
    xp = api.post("/api/tags", json={"nome": " XP "}).json()
    inter = api.post("/api/tags", json={"nome": "Inter"}).json()
    assert xp["nome"] == "XP" and xp["cor"] != inter["cor"]
    assert api.post("/api/tags", json={"nome": "xp"}).status_code == 409

    ativo = criar(api, manual(tag_ids=[xp["id"], inter["id"]]))
    assert {t["nome"] for t in ativo["tags"]} == {"XP", "Inter"}
    url = f"/api/tags/{xp['id']}"
    assert api.put(url, json={"nome": "inter", "cor": "rosa"}).status_code == 409
    assert api.put(url, json={"nome": "xp", "cor": "rosa"}).json()["cor"] == "rosa"
    assert [(t["nome"], t["total_ativos"]) for t in api.get("/api/tags").json()] == [("Inter", 1), ("xp", 1)]

    assert api.delete(url).status_code == 204
    assert [t["nome"] for t in api.get("/api/ativos").json()[0]["tags"]] == ["Inter"]


def test_recusa_post_que_outro_site_poderia_enviar(api):
    """Sem JSON no Content-Type o navegador dispensa a checagem de origem (CORS)."""
    resposta = api.post("/api/tags", content='{"nome":"X"}', headers={"content-type": "text/plain"})
    assert resposta.status_code == 422
