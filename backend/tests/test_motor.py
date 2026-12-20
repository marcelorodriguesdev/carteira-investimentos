import random
from decimal import Decimal as D

import pytest
from pydantic import ValidationError

from app.dominio.alocacao import (
    Compra, SaldoCategoria, alocar_categorias, calcular_compra, comprar_cotas, distribuir,
    distribuir_com_minimo, repartir,
)
from app.dominio.fundamentos import Fundamentos
from app.dominio.parametros import Parametros
from app.dominio.score import Candidato, alvos_por_nota, interpolar, numero, pontuar

P = Parametros()


def alocar(aporte, *categorias):
    saldos = [SaldoCategoria(i, D(m), D(v), e) for i, (m, v, e) in enumerate(categorias)]
    return [a.valor for a in alocar_categorias(saldos, D(aporte))]


# Categorias


def test_aporte_vai_na_proporcao_dos_deficits():
    # futuro 2000; alvos 1000/600/400; déficits 500/100/400
    assert alocar("1000", ("50", "500", True), ("30", "500", True), ("20", "0", True)) == [500, 100, 400]


def test_categoria_acima_da_meta_nao_recebe():
    assert alocar("100", ("50", "1000", True), ("50", "0", True)) == [0, 100]


def test_carteira_na_meta_segue_as_metas():
    assert alocar("100", ("70", "700", True), ("30", "300", True)) == [70, 30]


def test_carteira_vazia_segue_as_metas():
    assert alocar("1000", ("35", "0", True), ("60", "0", True), ("5", "0", True), ("0", "0", True)) == [
        350, 600, 50, 0,
    ]


def test_meta_zero_nunca_recebe():
    assert alocar("100", ("0", "0", True), ("100", "5000", True)) == [0, 100]
    assert alocar("100", ("0", "0", True), ("100", "0", False)) == [0, 0]


def test_categoria_sem_ativo_cede_a_parte():
    assert alocar("100", ("50", "0", False), ("50", "0", True)) == [0, 100]
    # A única com déficit não tem ativo: as outras dividem pelas metas.
    assert alocar("90", ("40", "0", False), ("20", "900", True), ("40", "900", True)) == [0, 30, 60]


def test_aporte_de_um_centavo():
    assert sum(alocar("0.01", ("50", "0", True), ("50", "0", True))) == D("0.01")


def test_metas_que_nao_somam_100_ainda_distribuem_tudo():
    """Proteção: o aporte passaria da soma dos déficits."""
    assert alocar("1000", ("10", "0", True), ("10", "0", True)) == [500, 500]


def test_centavos_sempre_fecham():
    sorteio = random.Random(7)
    for _ in range(300):
        n = sorteio.randint(1, 8)
        total = D(sorteio.randint(1, 10**7)) / 100
        pesos = [D(sorteio.randint(0, 1000)) / 10 for _ in range(n)]
        assert sum(repartir(total, pesos)) == total
        valores = distribuir(total, pesos, D(40))
        assert sum(valores) == total and min(valores) >= 0
        assert sum(distribuir_com_minimo(total, pesos, D(40), D(10))) == total


# Ativos


def test_distribui_pelo_score():
    assert distribuir(D(100), [D(50), D(30), D(20)], D(100)) == [50, 30, 20]
    assert distribuir(D(100), [], D(40)) == []


def test_teto_por_ativo_passa_o_excesso_adiante():
    assert distribuir(D(100), [D(80), D(10), D(10)], D(40)) == [40, 30, 30]


@pytest.mark.parametrize(
    "scores,esperado", [([90], [100]), ([90, 10], [75, 25]), ([60, 40], [60, 40]), ([0, 0], [50, 50])]
)
def test_teto_afrouxa_com_poucos_ativos(scores, esperado):
    assert distribuir(D(100), [D(s) for s in scores], D(40)) == esperado


def test_aporte_pequeno_nao_vira_migalhas():
    assert distribuir_com_minimo(D(15), [D(50), D(60), D(40)], D(40), D(10)) == [0, 15, 0]
    assert distribuir_com_minimo(D(5), [D(50), D(60)], D(40), D(10)) == [0, 5]


# Cotas inteiras


def test_cotas_inteiras_aproveitam_a_sobra():
    cotas, sobra = comprar_cotas([D(50), D(50)], [D(40), D(20)], D(100))
    assert (cotas, sobra) == ([1, 3], D(0))


def test_cotas_caras_demais_sobram():
    assert comprar_cotas([D(30)], [D(40)], D(40)) == ([0], D(30))
    assert comprar_cotas([], [], D(40)) == ([], D(0))


def test_sobra_respeita_o_teto():
    cotas, sobra = comprar_cotas([D(60), D(40)], [D(10), D(500)], D(40))
    assert (cotas, sobra) == ([7, 0], D(30))  # teto de 75% com dois ativos


def test_ativo_fora_da_sugestao_nao_recebe_a_sobra():
    assert comprar_cotas([D(50), D(0)], [D(40), D(5)], D(40)) == ([1, 0], D(10))


def test_calcular_compra():
    assert calcular_compra(D(1000), D(100), D(5), False) == Compra(D(1000), D(200), D(2))
    assert calcular_compra(D(100), D("40.69"), None, True) == Compra(D("81.38"), D("81.38"), D(2))
    assert calcular_compra(D(100), None, None, False) == Compra(D(100), D(100), None)
    assert calcular_compra(D(10), D(3), None, False).quantidade == D("3.33333333")


# Score

BOA = Fundamentos(
    roe=D("0.22"), roes_anuais=(D("0.21"), D("0.22"), D("0.23")), divida_patrimonio=D("0.3"),
    margem_liquida=D("0.2"), caixa_livre=D(1), pl=D(12), pvp=D(2), peg=D("0.8"),
    crescimento_lucro=D("0.15"), anos_em_alta=D(1), maxima_52s=D(100), media_200d=D(90),
)
RUIM = Fundamentos(
    prejuizo=True, roe=D("-0.1"), divida_patrimonio=D(3), margem_liquida=D("-0.2"), caixa_livre=D(-1),
    pvp=D(6), crescimento_lucro=D("-0.3"), anos_em_alta=D(0), maxima_52s=D(100), media_200d=D(90),
)


def candidato(**extra):
    base = dict(tipo="acao", preco=D(82), nota=D(8), valor_atual=D(0), valor_alvo=D(100), fundamentos=BOA)
    return Candidato(**base | extra)


def componente(score, chave):
    return next(c for c in score.componentes if c.chave == chave)


def test_interpolacao():
    curva = [("0", 0), ("10", 100)]
    assert [interpolar(D(x), curva) for x in ("-5", "5", "20")] == [0, 50, 100]


def test_empresa_boa_supera_a_ruim_e_explica():
    boa, ruim = pontuar(candidato(), P), pontuar(candidato(fundamentos=RUIM), P)
    assert boa.pontos > 80 > 40 > ruim.pontos
    assert boa.destaques == ["PEG 0,8", "ROE 22%", "18% abaixo da máxima de 52 semanas", "nova posição", "nota 8"]
    assert not boa.dados_incompletos


def test_faca_caindo_nao_pontua():
    score = pontuar(candidato(fundamentos=RUIM, preco=D(30)), P)
    assert componente(score, "em_baixa").pontos == 0
    assert "qualidade" in componente(score, "em_baixa").aviso
    sem_piso = P.model_copy(update={"piso_qualidade": D(0)})
    assert componente(pontuar(candidato(fundamentos=RUIM, preco=D(30)), sem_piso), "em_baixa").pontos == 100


def test_sem_nenhum_dado_fica_neutro_e_avisa():
    score = pontuar(candidato(fundamentos=None), P)
    assert score.dados_incompletos and not score.sem_fundamentos
    assert componente(score, "buffett").pontos == componente(score, "lynch").pontos == 50


def test_dado_faltando_conta_neutro():
    score = pontuar(candidato(fundamentos=Fundamentos(**{**BOA.__dict__, "pvp": None})), P)
    detalhe = next(d for d in componente(score, "buffett").detalhes if d.nome == "P/VP")
    assert detalhe.pontos == 50 and score.dados_incompletos


def test_banco_nao_e_punido_por_divida_e_caixa():
    banco = Fundamentos(**{**BOA.__dict__, "financeira": True, "divida_patrimonio": None, "caixa_livre": None})
    score = pontuar(candidato(fundamentos=banco), P)
    assert not score.dados_incompletos
    assert [d.pontos for d in componente(score, "buffett").detalhes if "bancos" in d.texto] == [None, None]


@pytest.mark.parametrize("peg,melhor_que", [("0.8", "1.5"), ("1.5", "2.5"), ("2.5", "3.5")])
def test_peg_menor_e_melhor(peg, melhor_que):
    def pontos(valor):
        return componente(pontuar(candidato(fundamentos=Fundamentos(peg=D(valor))), P), "lynch").pontos

    assert pontos(peg) > pontos(melhor_que)


def test_patrimonio_negativo_e_o_pior_caso():
    negativo = Fundamentos(**{**BOA.__dict__, "divida_patrimonio": D(-2), "pvp": D(-3)})
    detalhes = componente(pontuar(candidato(fundamentos=negativo), P), "buffett").detalhes
    assert [d.pontos for d in detalhes if d.nome in ("Dívida sobre patrimônio", "P/VP")] == [0, 0]


def test_pl_comparado_ao_proprio_historico():
    def pontos(historico):
        f = Fundamentos(**{**BOA.__dict__, "pl": D(20), "pl_historico": D(historico)})
        return componente(pontuar(candidato(fundamentos=f), P), "buffett").pontos

    assert pontos("30") > pontos("20") > pontos("12")


def test_etf_usa_so_baixa_deficit_e_nota():
    precos = Fundamentos(maxima_52s=D(100), media_200d=D(90))
    score = pontuar(candidato(tipo="etf", fundamentos=precos), P)
    assert score.sem_fundamentos and not score.dados_incompletos
    assert [c.chave for c in score.componentes] == ["em_baixa", "deficit", "nota"]


def test_renda_fixa_usa_so_deficit_e_nota():
    score = pontuar(candidato(tipo="renda_fixa", preco=None, fundamentos=None, valor_atual=D(50)), P)
    assert [c.chave for c in score.componentes] == ["deficit", "nota"]
    assert score.pontos == ((50 * D(40) + 80 * D(30)) / 70).quantize(D("0.01"))
    assert not score.dados_incompletos


def test_alvos_por_nota():
    assert alvos_por_nota(D(100), [D(10), None, D(5), D(0)]) == [50, 25, 25, 0]
    assert alvos_por_nota(D(100), [D(0)]) == [0]


def test_numeros_em_portugues():
    assert [numero(D(v)) for v in ("1234.56", "10", "0.8", "100")] == ["1.234,6", "10", "0,8", "100"]
    assert numero(D(100), 0) == "100"


def test_fundamentos_ida_e_volta():
    assert Fundamentos.de_json({**BOA.para_json(), "campo_antigo": 1}) == BOA


@pytest.mark.parametrize(
    "dados",
    [
        {"peso_buffett": 0, "peso_lynch": 0, "peso_em_baixa": 0, "peso_deficit": 0, "peso_nota": 0},
        {"sem_fundamentos_deficit": 0, "sem_fundamentos_nota": 0},
        {"pl_barato": 30, "pl_caro": 10},
        {"concentracao_maxima": 5},
    ],
)
def test_parametros_invalidos(dados):
    with pytest.raises(ValidationError):
        Parametros(**dados)
