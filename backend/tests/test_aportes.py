from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D

import pytest
from sqlalchemy import func, select

from app.dominio.fundamentos import Fundamentos
from app.modelos import Aporte, AporteItem, Ativo, Fluxo, Fundamento, ValorManual
from app.servicos import snapshots
from tests.test_carteira import BRASIL, api, atualizar, criar, edicao, envelhecer, manual, mercado  # noqa: F401
from tests.test_visao_geral import HOJE, relogio, rendimento  # noqa: F401

CHAVE = "chave-de-teste-0001"


def petr(**extra):
    return mercado(categoria_id=BRASIL, nome="Petrobras", ticker="PETR4.SA", subtipo="acao", quantidade="0", **extra)


def simular(api, valor="1000.00"):  # noqa: F811
    r = api.post("/api/aportes/simular", json={"valor_brl": valor})
    assert r.status_code == 200, r.text
    return r.json()


def metas(api, *valores):  # noqa: F811
    corpo = [{"categoria_id": i, "meta_percentual": v} for i, v in enumerate(valores, start=1)]
    r = api.put("/api/categorias/metas", json=corpo)
    assert r.status_code == 200, r.text


def item(ativo, valor, preco=None, **extra):
    return {"ativo_id": ativo, "valor_brl": valor, "preco": preco} | extra


def confirmar(api, *itens, chave=CHAVE, cambio="5.00"):  # noqa: F811
    return api.post("/api/aportes", json={"chave": chave, "cambio": cambio, "itens": list(itens)})


def desfazer(api, aporte):  # noqa: F811
    return api.post(f"/api/aportes/{aporte}/desfazer")


def posicoes(api):  # noqa: F811
    return {
        linha["ativo"]["nome"]: D(linha["ativo"]["valor_atual_manual"] or linha["ativo"]["quantidade"])
        for linha in api.get("/api/carteira").json()["linhas"]
    }


@pytest.fixture
def carteira(api):  # noqa: F811
    """VOO R$ 6.000 e CDB R$ 4.000, com dólar a 5."""
    ids = {"VOO": criar(api, mercado()), "CDB": criar(api, manual())}
    atualizar(api)
    return ids


# Simulação


def test_simulacao_prioriza_quem_esta_abaixo_da_meta(api, carteira):  # noqa: F811
    corpo = simular(api)
    # Stocks já passou da meta; Cripto está abaixo, mas sem ativo.
    assert [(i["nome"], i["valor_brl"]) for i in corpo["itens"]] == [("CDB", "1000.00"), ("VOO", "0.00")]
    assert any("Cripto" in a for a in corpo["avisos"])
    assert corpo["nao_alocado"] == "0.00"
    assert corpo["itens"][0]["motivo"].startswith("Renda Fixa BR 20 p.p. abaixo da meta")
    rf = corpo["categorias"][1]
    assert (rf["percentual_atual"], rf["percentual_depois"]) == ("40.00", "45.45")


def test_simulacao_nao_grava_posicao(api, carteira):  # noqa: F811
    antes = posicoes(api)
    simular(api)
    assert posicoes(api) == antes and api.get("/api/aportes").json() == []


def test_simulacao_usa_cotas_inteiras_e_mostra_a_sobra(api, carteira):  # noqa: F811
    criar(api, petr())
    metas(api, "0", "0", "0", "100")
    corpo = simular(api, "100.00")
    assert (corpo["itens"][0]["quantidade"], corpo["itens"][0]["valor_brl"]) == ("2", "80.00")
    assert corpo["nao_alocado"] == "20.00"
    config = api.get("/api/configuracoes/aporte").json()["atual"] | {"cotas_inteiras_b3": False}
    assert api.put("/api/configuracoes/aporte", json=config).status_code == 200
    assert simular(api, "100.00")["itens"][0]["quantidade"] == "2.50000000"


def test_fundamentos_entram_no_score_e_ficam_em_cache(api, sessao, provedor):  # noqa: F811
    metas(api, "0", "0", "0", "100")
    criar(api, petr())
    assert simular(api)["itens"][0]["dados_incompletos"]
    provedor.empresas["PETR4.SA"] = Fundamentos(peg=D("0.8"), roe=D("0.22"))
    sugestao = simular(api)["itens"][0]
    assert "PEG 0,8; ROE 22%" in sugestao["motivo"]
    assert sugestao["componentes"][0]["chave"] == "buffett"
    provedor.fora_do_ar = True
    envelhecer(sessao, hours=1)
    assert "PEG 0,8" in simular(api)["itens"][0]["motivo"]
    assert sessao.scalar(select(func.count()).select_from(Fundamento)) == 1


def test_nota_zero_nao_e_sugerida(api, carteira):  # noqa: F811
    api.put(f"/api/ativos/{carteira['CDB']}", json=edicao(manual(), nota="0"))
    cdb = next(i for i in simular(api)["itens"] if i["nome"] == "CDB")
    assert (cdb["valor_brl"], cdb["score"], cdb["motivo"]) == ("0.00", None, "Nota 0, fora das sugestões")


def test_sem_ativos_avisa(api):  # noqa: F811
    corpo = simular(api)
    assert corpo["itens"] == [] and corpo["nao_alocado"] == "1000.00"
    assert "Cadastre um ativo" in corpo["avisos"][-1]


def test_sem_cambio_explica(api, provedor):  # noqa: F811
    provedor.fora_do_ar = True
    r = api.post("/api/aportes/simular", json={"valor_brl": "100"})
    assert r.status_code == 503 and "dólar" in r.json()["detail"]


@pytest.mark.parametrize("valor", ["0", "-5", "1.001", 100.5, "abc"])
def test_valor_invalido(api, valor):  # noqa: F811
    assert api.post("/api/aportes/simular", json={"valor_brl": valor}).status_code == 422


# Revisão


def test_revisao_usa_o_cambio_informado(api, carteira):  # noqa: F811
    corpo = {"cambio": "6.00", "itens": [{"ativo_id": carteira["VOO"], "valor_brl": "3600.00"}]}
    r = api.post("/api/aportes/revisar", json=corpo).json()
    assert (r["itens"][0]["valor_nativo"], D(r["itens"][0]["quantidade"])) == ("600.00", 1)
    assert r["total_brl"] == "3600.00"


def test_revisao_avisa_quando_nao_alcanca_uma_cota(api, carteira):  # noqa: F811
    ativo = criar(api, petr())
    r = api.post("/api/aportes/revisar", json={"itens": [{"ativo_id": ativo, "valor_brl": "39.99"}]}).json()
    assert r["itens"] == [] and "não alcança uma cota" in r["avisos"][0]


# Confirmação


def test_confirmar_atualiza_posicoes_fluxos_e_historico(api, carteira, sessao):  # noqa: F811
    r = confirmar(api, item(carteira["VOO"], "1500.00", "600", motivo="porque sim"), item(carteira["CDB"], "500.00"))
    assert r.status_code == 200, r.text
    assert r.json()["valor_total_brl"] == "2000.00"
    assert posicoes(api) == {"VOO": D("2.5"), "CDB": D("4500")}
    assert api.get("/api/carteira").json()["total"]["brl"] == "12000.00"
    fluxos = sessao.scalars(select(Fluxo).where(Fluxo.aporte_id.is_not(None)).order_by(Fluxo.id))
    assert [(f.valor_brl, f.valor_usd) for f in fluxos] == [(1500, 300), (500, 100)]
    historico = api.get("/api/aportes").json()
    assert historico[0]["pode_desfazer"] and historico[0]["itens"][0]["motivo"] == "porque sim"


def test_aporte_nao_conta_como_rendimento(api, carteira, relogio):  # noqa: F811
    relogio(HOJE.replace(day=11))
    aporte = confirmar(api, item(carteira["VOO"], "1500.00", "600"), item(carteira["CDB"], "500.00")).json()["id"]
    assert rendimento(api, "dia")[0] == "0.00"
    desfazer(api, aporte)
    assert rendimento(api, "dia")[0] == "0.00"


def test_spread_do_cambio_aparece_como_custo(api, carteira, relogio):  # noqa: F811
    relogio(HOJE.replace(day=11))
    confirmar(api, item(carteira["VOO"], "3600.00", "600"), cambio="6.00")
    assert rendimento(api, "dia")[0] == "-600.00"


def test_posicao_antiga_sem_fluxo_entra_antes_do_aporte(api, provedor, sessao):  # noqa: F811
    """Cadastro feito sem câmbio: o aporte não pode fazer o saldo antigo virar lucro."""
    ativo = criar(api, manual())
    sessao.query(Fluxo).delete()
    sessao.commit()
    atualizar(api)
    sessao.query(Fluxo).delete()
    sessao.commit()
    confirmar(api, item(ativo, "500.00"))
    assert rendimento(api, "inicio")[0] == "0.00"


def test_clique_duplo_grava_um_so(api, carteira, sessao):  # noqa: F811
    with ThreadPoolExecutor(5) as executor:
        respostas = list(executor.map(lambda _: confirmar(api, item(carteira["CDB"], "500.00")), range(5)))
    assert {(r.status_code, r.json()["id"]) for r in respostas} == {(200, 1)}
    assert posicoes(api)["CDB"] == 4500
    assert sessao.scalar(select(func.count()).select_from(Aporte)) == 1


def test_mesma_chave_com_outro_conteudo_e_recusada(api, carteira):  # noqa: F811
    confirmar(api, item(carteira["CDB"], "500.00"))
    assert confirmar(api, item(carteira["CDB"], "500")).status_code == 200  # mesmo valor, outra escrita
    assert confirmar(api, item(carteira["CDB"], "600.00")).status_code == 409
    assert posicoes(api)["CDB"] == 4500


def test_falha_no_meio_nao_deixa_rastro(api, carteira, sessao, monkeypatch):  # noqa: F811
    def quebrar(_):
        raise RuntimeError("queda")

    with monkeypatch.context() as m:
        m.setattr(snapshots, "registrar", quebrar)
        with pytest.raises(RuntimeError):
            confirmar(api, item(carteira["VOO"], "1500.00", "600"), item(carteira["CDB"], "500.00"))
    assert posicoes(api) == {"VOO": 2, "CDB": 4000}
    assert [sessao.scalar(select(func.count()).select_from(m)) for m in (Aporte, AporteItem)] == [0, 0]
    assert sessao.scalar(select(func.count()).select_from(ValorManual)) == 1
    assert confirmar(api, item(carteira["CDB"], "500.00")).status_code == 200


def test_confirmacao_invalida_nao_grava_nada(api, carteira):  # noqa: F811
    cdb, voo = carteira["CDB"], carteira["VOO"]
    assert confirmar(api, item(cdb, "10"), item(cdb, "10")).status_code == 422
    assert confirmar(api, item(cdb, "10"), item(999, "10")).status_code == 404
    assert confirmar(api, item(cdb, "10"), item(voo, "10")).status_code == 409  # sem preço
    assert confirmar(api).status_code == 422
    assert posicoes(api) == {"VOO": 2, "CDB": 4000} and api.get("/api/aportes").json() == []


def test_sugestao_de_cotas_confirma_a_mesma_quantidade(api, carteira, provedor):  # noqa: F811
    """Preço com fração de centavo não pode perder uma cota no arredondamento."""
    provedor.definir("PETR4.SA", "40.6947", "BRL")
    ativo = criar(api, petr())
    metas(api, "0", "0", "0", "100")
    sugerido = simular(api, "130.00")["itens"][0]
    assert sugerido["quantidade"] == "3"
    revisado = api.post(
        "/api/aportes/revisar", json={"itens": [{"ativo_id": ativo, "valor_brl": sugerido["valor_brl"]}]}
    ).json()["itens"][0]
    assert revisado["quantidade"] == "3"
    assert confirmar(api, item(ativo, revisado["valor_informado"], revisado["preco"])).status_code == 200
    assert posicoes(api)["Petrobras"] == 3


# Desfazer


def test_desfazer_volta_tudo(api, carteira, sessao):  # noqa: F811
    nova = criar(api, petr(ativo_em_watchlist=True))
    aporte = confirmar(
        api, item(carteira["VOO"], "1500.00", "600"), item(carteira["CDB"], "500.00"), item(nova, "80.00", "40")
    ).json()["id"]
    assert not sessao.get(Ativo, nova).ativo_em_watchlist
    for _ in range(2):  # repetir não desfaz de novo
        r = desfazer(api, aporte)
        assert r.status_code == 200 and r.json()["status"] == "desfeito"
    sessao.expire_all()
    assert posicoes(api) == {"VOO": 2, "CDB": 4000, "Petrobras": 0}
    assert sessao.get(Ativo, nova).ativo_em_watchlist
    assert sum(f.valor_brl for f in sessao.scalars(select(Fluxo).where(Fluxo.aporte_id == aporte))) == 0
    assert not api.get("/api/aportes").json()[0]["pode_desfazer"]


def test_so_o_ultimo_pode_ser_desfeito(api, carteira):  # noqa: F811
    primeiro = confirmar(api, item(carteira["CDB"], "100.00")).json()["id"]
    segundo = confirmar(api, item(carteira["CDB"], "200.00"), chave="outra-chave-0000002").json()["id"]
    assert desfazer(api, primeiro).status_code == 409
    assert desfazer(api, segundo).status_code == 200
    assert desfazer(api, primeiro).status_code == 200
    assert posicoes(api)["CDB"] == 4000


def test_desfazer_recusa_se_o_valor_manual_mudou(api, carteira):  # noqa: F811
    aporte = confirmar(api, item(carteira["VOO"], "1500.00", "600"), item(carteira["CDB"], "500.00")).json()["id"]
    api.post(f"/api/ativos/{carteira['CDB']}/valores", json={"valor": "4600.00", "movimentacao": False})
    r = desfazer(api, aporte)
    assert r.status_code == 409 and "CDB" in r.json()["detail"]
    assert posicoes(api) == {"VOO": D("2.5"), "CDB": 4600}


def test_desfazer_recusa_se_vendeu_ou_removeu(api, carteira):  # noqa: F811
    voo = carteira["VOO"]
    aporte = confirmar(api, item(voo, "1500.00", "600")).json()["id"]
    api.put(f"/api/ativos/{voo}", json=edicao(mercado(), quantidade="0.1"))
    assert desfazer(api, aporte).status_code == 409
    api.delete(f"/api/ativos/{voo}")
    assert "removido" in desfazer(api, aporte).json()["detail"]


def test_valor_vindo_de_aporte_so_sai_pelo_aporte(api, carteira):  # noqa: F811
    cdb = carteira["CDB"]
    confirmar(api, item(cdb, "500.00"))
    ultimo = api.get(f"/api/ativos/{cdb}/valores").json()[0]["id"]
    r = api.delete(f"/api/ativos/{cdb}/valores/{ultimo}")
    assert r.status_code == 409 and "Desfaça o aporte" in r.json()["detail"]


# Configurações


def test_configuracoes(api):  # noqa: F811
    inicial = api.get("/api/configuracoes/aporte").json()
    assert inicial["atual"] == inicial["padrao"] and inicial["atual"]["peso_buffett"] == "35"
    novo = inicial["atual"] | {"peso_buffett": "50"}
    assert api.put("/api/configuracoes/aporte", json=novo).json()["atual"]["peso_buffett"] == "50"
    assert api.get("/api/configuracoes/aporte").json()["atual"]["peso_buffett"] == "50"
    ruim = inicial["atual"] | {"pl_barato": "40"}
    assert "barato" in api.put("/api/configuracoes/aporte", json=ruim).json()["detail"]
