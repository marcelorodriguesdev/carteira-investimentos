"""Score explicável de 0 a 100, inspirado em Warren Buffett e Peter Lynch. Funções puras."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal

from app.dominio.fundamentos import Fundamentos
from app.dominio.parametros import Parametros

D = Decimal
NEUTRO = D(50)
NOTA_NEUTRA = D(5)


@dataclass(frozen=True)
class Detalhe:
    nome: str
    texto: str
    pontos: Decimal | None  # None quando o critério não se aplica


@dataclass(frozen=True)
class Componente:
    chave: str
    nome: str
    peso: Decimal
    pontos: Decimal
    detalhes: list[Detalhe] = field(default_factory=list)
    aviso: str | None = None


@dataclass(frozen=True)
class Score:
    pontos: Decimal
    componentes: list[Componente]
    sem_fundamentos: bool
    dados_incompletos: bool
    destaques: list[str]


@dataclass(frozen=True)
class Candidato:
    tipo: str  # valor de Subtipo
    preco: Decimal | None
    nota: Decimal | None
    valor_atual: Decimal
    valor_alvo: Decimal
    fundamentos: Fundamentos | None = None


def numero(valor: Decimal, casas: int = 1) -> str:
    texto = f"{valor:,.{casas}f}"
    if casas:
        texto = texto.rstrip("0").rstrip(".")
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def porcento(fracao: Decimal) -> str:
    return f"{numero(fracao * 100, 0)}%"


def interpolar(x: Decimal, curva: Sequence[tuple[str | Decimal, int]]) -> Decimal:
    """Pontos na curva, em linha reta entre os vértices e constante nas pontas."""
    pontos = [(D(a), D(b)) for a, b in curva]
    if x <= pontos[0][0]:
        return pontos[0][1]
    for (x0, y0), (x1, y1) in zip(pontos, pontos[1:], strict=False):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pontos[-1][1]


def _media(valores: Sequence[Decimal]) -> Decimal:
    return sum(valores, D(0)) / len(valores) if valores else NEUTRO


class _Analise:
    """Acumula os critérios de um estilo e percebe o que faltou."""

    def __init__(self):
        self.detalhes: list[Detalhe] = []
        self.incompleto = False

    def medir(self, nome: str, texto: str, pontos: Decimal) -> None:
        self.detalhes.append(Detalhe(nome, texto, pontos))

    def ausente(self, nome: str) -> None:
        self.incompleto = True
        self.detalhes.append(Detalhe(nome, "sem dado, conta como neutro", NEUTRO))

    def nao_se_aplica(self, nome: str) -> None:
        self.detalhes.append(Detalhe(nome, "não se aplica a bancos e seguradoras", None))

    @property
    def pontos(self) -> Decimal:
        return _media([d.pontos for d in self.detalhes if d.pontos is not None])


def _divida(analise: _Analise, f: Fundamentos) -> None:
    nome = "Dívida sobre patrimônio"
    if f.financeira:
        analise.nao_se_aplica(nome)
    elif f.divida_patrimonio is None:
        analise.ausente(nome)
    else:
        curva = [("0", 100), ("0.5", 80), ("1", 50), ("2", 0)]
        # Patrimônio negativo dá dívida negativa: é o pior caso, não o melhor.
        pontos = interpolar(f.divida_patrimonio, curva) if f.divida_patrimonio >= 0 else D(0)
        analise.medir(nome, porcento(f.divida_patrimonio), pontos)


def _buffett(f: Fundamentos, p: Parametros) -> _Analise:
    a = _Analise()

    anuais = f.roes_anuais if len(f.roes_anuais) >= 3 else ()
    roe = _media(anuais) if anuais else f.roe
    if roe is None:
        a.ausente("ROE")
    else:
        pontos = interpolar(roe, [("0", 0), ("0.10", 50), ("0.20", 100)])
        texto = porcento(roe)
        if anuais:
            bons = sum(1 for r in anuais if r >= D("0.10"))
            pontos = pontos * D("0.7") + D(100 * bons) / len(anuais) * D("0.3")
            texto = f"média de {porcento(roe)}; acima de 10% em {bons} de {len(anuais)} anos"
        a.medir("ROE", texto, pontos)

    _divida(a, f)

    if f.margem_liquida is None:
        a.ausente("Margem líquida")
    else:
        curva = [("0", 0), ("0.10", 60), ("0.20", 100)]
        a.medir("Margem líquida", porcento(f.margem_liquida), interpolar(f.margem_liquida, curva))

    if f.financeira:
        a.nao_se_aplica("Fluxo de caixa livre")
    elif f.caixa_livre is None:
        a.ausente("Fluxo de caixa livre")
    else:
        positivo = f.caixa_livre > 0
        a.medir("Fluxo de caixa livre", "positivo" if positivo else "negativo", D(100 if positivo else 0))

    if f.prejuizo:
        a.medir("P/L", "empresa com prejuízo", D(0))
    elif f.pl is None:
        a.ausente("P/L")
    else:
        pontos = interpolar(f.pl, [(p.pl_barato, 100), (p.pl_caro, 0)])
        texto = numero(f.pl)
        if f.pl_historico:
            relativo = interpolar(f.pl / f.pl_historico, [("0.7", 100), ("1", 60), ("1.5", 0)])
            pontos = (pontos + relativo) / 2
            texto += f"; mediana dos últimos anos {numero(f.pl_historico)}"
        a.medir("P/L", texto, pontos)

    if f.pvp is None:
        a.ausente("P/VP")
    else:
        pontos = interpolar(f.pvp, [(p.pvp_barato, 100), (p.pvp_caro, 0)]) if f.pvp > 0 else D(0)
        a.medir("P/VP", numero(f.pvp), pontos)
    return a


def _lynch(f: Fundamentos) -> _Analise:
    a = _Analise()
    if f.prejuizo:
        a.medir("PEG", "empresa com prejuízo", D(0))
    elif f.peg is not None and f.peg > 0:
        a.medir("PEG", numero(f.peg), interpolar(f.peg, [("0.5", 100), ("1", 80), ("2", 40), ("3", 0)]))
    elif f.crescimento_lucro is not None and f.crescimento_lucro <= 0:
        a.medir("PEG", "lucro sem crescimento", D(0))
    else:
        a.ausente("PEG")

    if f.crescimento_lucro is None:
        a.ausente("Crescimento do lucro")
    else:
        # Crescimento explosivo raramente se sustenta, então não leva nota máxima.
        curva = [("-0.05", 0), ("0", 20), ("0.10", 70), ("0.20", 100), ("0.30", 100), ("0.60", 70)]
        pontos = interpolar(f.crescimento_lucro, curva)
        texto = f"{porcento(f.crescimento_lucro)} ao ano"
        if f.anos_em_alta is not None:
            pontos = pontos * D("0.7") + f.anos_em_alta * 100 * D("0.3")
            texto += f"; subiu em {porcento(f.anos_em_alta)} dos anos"
        a.medir("Crescimento do lucro", texto, pontos)

    _divida(a, f)
    return a


def _em_baixa(preco: Decimal | None, f: Fundamentos | None) -> tuple[_Analise, Decimal | None]:
    a = _Analise()
    queda = None
    if f is None or preco is None or not f.maxima_52s:
        a.ausente("Máxima de 52 semanas")
    else:
        queda = max(D(0), 1 - preco / f.maxima_52s)
        curva = [("0", 0), ("0.10", 40), ("0.30", 100)]
        a.medir("Máxima de 52 semanas", f"{porcento(queda)} abaixo", interpolar(queda, curva))
    if f is None or preco is None or not f.media_200d:
        a.ausente("Média de 200 dias")
    else:
        distancia = 1 - preco / f.media_200d
        lado = "abaixo" if distancia > 0 else "acima"
        curva = [("0", 0), ("0.05", 50), ("0.15", 100)]
        a.medir("Média de 200 dias", f"{porcento(abs(distancia))} {lado}", interpolar(distancia, curva))
    return a, queda


def pontuar(c: Candidato, p: Parametros) -> Score:
    tem_fundamentos = c.tipo == "acao"
    tem_cotacao = c.tipo != "renda_fixa" and c.preco is not None
    f = c.fundamentos or Fundamentos()
    componentes: list[Componente] = []
    destaques: list[str] = []
    incompleto = False
    oportunidade = True

    if tem_fundamentos:
        buffett, lynch = _buffett(f, p), _lynch(f)
        incompleto = buffett.incompleto or lynch.incompleto
        componentes += [
            Componente("buffett", "Qualidade e preço (Buffett)", p.peso_buffett, buffett.pontos, buffett.detalhes),
            Componente("lynch", "Crescimento (Lynch)", p.peso_lynch, lynch.pontos, lynch.detalhes),
        ]
        pesos = p.peso_buffett + p.peso_lynch
        qualidade = (
            (buffett.pontos * p.peso_buffett + lynch.pontos * p.peso_lynch) / pesos
            if pesos
            else (buffett.pontos + lynch.pontos) / 2
        )
        oportunidade = qualidade >= p.piso_qualidade
        if f.peg is not None and f.peg > 0 and not f.prejuizo:
            destaques.append(f"PEG {numero(f.peg)}")
        if f.roe is not None:
            destaques.append(f"ROE {porcento(f.roe)}")

    if tem_cotacao:
        analise, queda = _em_baixa(c.preco, c.fundamentos)
        incompleto = incompleto or analise.incompleto
        em_queda = queda is not None and queda >= D("0.05")
        componentes.append(
            Componente(
                "em_baixa", "Em baixa",
                p.peso_em_baixa if tem_fundamentos else p.sem_fundamentos_em_baixa,
                analise.pontos if oportunidade else D(0),
                analise.detalhes,
                None if oportunidade else "Não pontua: a qualidade está abaixo do piso",
            )
        )
        if em_queda:
            texto = f"{porcento(queda)} abaixo da máxima de 52 semanas"
            destaques.append(texto if oportunidade else f"{texto}, sem contar como oportunidade")

    falta = max(D(0), c.valor_alvo - c.valor_atual) / c.valor_alvo if c.valor_alvo > 0 else D(0)
    texto = f"{porcento(falta)} abaixo do alvo" if falta > 0 else "já chegou ao alvo"
    componentes.append(
        Componente(
            "deficit", "Espaço até o alvo",
            p.peso_deficit if tem_fundamentos else p.sem_fundamentos_deficit,
            falta * 100, [Detalhe("Posição", texto, falta * 100)],
        )
    )
    if not c.valor_atual:
        destaques.append("nova posição")
    elif falta >= D("0.01"):
        destaques.append(f"posição {texto}")

    nota = NOTA_NEUTRA if c.nota is None else c.nota
    texto_nota = "sem nota, conta como 5" if c.nota is None else numero(c.nota)
    componentes.append(
        Componente(
            "nota", "Minha nota",
            p.peso_nota if tem_fundamentos else p.sem_fundamentos_nota,
            nota * 10, [Detalhe("Nota", texto_nota, nota * 10)],
        )
    )
    if c.nota is not None:
        destaques.append(f"nota {numero(c.nota)}")

    pesos = sum((k.peso for k in componentes), D(0))
    pontos = sum((k.peso * k.pontos for k in componentes), D(0)) / pesos if pesos else NEUTRO
    return Score(pontos.quantize(D("0.01")), componentes, not tem_fundamentos, incompleto, destaques)


def alvos_por_nota(alvo_categoria: Decimal, notas: Sequence[Decimal | None]) -> list[Decimal]:
    """Divide o alvo da categoria entre os ativos na proporção das notas."""
    pesos = [NOTA_NEUTRA if n is None else n for n in notas]
    soma = sum(pesos, D(0))
    return [alvo_categoria * peso / soma if soma else D(0) for peso in pesos]
