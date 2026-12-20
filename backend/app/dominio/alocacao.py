"""Como dividir o dinheiro do aporte. Funções puras, sempre fechando nos centavos."""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal
from fractions import Fraction

ZERO = Decimal("0.00")


def _fechar_centavos(total: int, ideais: Sequence[Fraction]) -> list[Decimal]:
    """Arredonda para baixo e entrega os centavos restantes a quem perdeu mais."""
    pisos = [int(i) for i in ideais]
    por_perda = sorted(range(len(ideais)), key=lambda i: ideais[i] - pisos[i], reverse=True)
    for i in por_perda[: total - sum(pisos)]:
        pisos[i] += 1
    return [Decimal(p) / 100 for p in pisos]


def repartir(total: Decimal, pesos: Sequence[Decimal]) -> list[Decimal]:
    """Divide na proporção dos pesos. Pesos todos zerados dividem por igual."""
    if not pesos:
        return []
    fracoes = [Fraction(p) for p in pesos]
    if not sum(fracoes):
        fracoes = [Fraction(1)] * len(pesos)
    centavos = int(total * 100)
    soma = sum(fracoes)
    return _fechar_centavos(centavos, [centavos * f / soma for f in fracoes])


@dataclass(frozen=True)
class SaldoCategoria:
    id: int
    meta: Decimal  # percentual, 0 a 100
    valor: Decimal
    elegivel: bool = True  # tem algum ativo que pode receber


@dataclass(frozen=True)
class AlocacaoCategoria:
    id: int
    alvo: Decimal
    deficit: Decimal
    valor: Decimal


def alocar_categorias(saldos: Sequence[SaldoCategoria], aporte: Decimal) -> list[AlocacaoCategoria]:
    """Leva o aporte às categorias abaixo da meta, na proporção do que falta em cada uma.

    Categoria sem ativo elegível cede a parte às demais. Sem déficit entre as elegíveis, vale a
    proporção das metas. Meta 0% nunca recebe.
    """
    futuro = sum((s.valor for s in saldos), ZERO) + aporte
    alvos = [s.meta * futuro / 100 for s in saldos]
    deficits = [max(ZERO, alvo - s.valor) for s, alvo in zip(saldos, alvos, strict=True)]

    pesos = [d if s.elegivel else ZERO for s, d in zip(saldos, deficits, strict=True)]
    if not sum(pesos):
        pesos = [s.meta if s.elegivel else ZERO for s in saldos]
    valores = repartir(aporte, pesos) if sum(pesos) else [ZERO] * len(saldos)
    return [
        AlocacaoCategoria(s.id, alvo, deficit, valor)
        for s, alvo, deficit, valor in zip(saldos, alvos, deficits, valores, strict=True)
    ]


def teto_efetivo(concentracao: Decimal, quantos: int) -> Fraction:
    """Com poucos ativos o teto não fecha 100%. Aí ele afrouxa, mas ainda deixa o score pesar:
    com dois ativos, até 75% em um deles."""
    teto = Fraction(concentracao) / 100
    return teto if teto * quantos >= 1 else min(Fraction(1), Fraction(3, 2 * quantos))


def distribuir(total: Decimal, scores: Sequence[Decimal], concentracao: Decimal) -> list[Decimal]:
    """Divide na proporção dos scores, sem passar do teto por ativo."""
    if not scores:
        return []
    centavos = int(total * 100)
    teto = teto_efetivo(concentracao, len(scores)) * centavos
    ideais = [Fraction(0)] * len(scores)
    livres = set(range(len(scores)))
    restante = Fraction(centavos)
    while livres:
        soma = sum(Fraction(scores[i]) for i in livres)
        parte = {i: restante * (Fraction(scores[i]) / soma if soma else Fraction(1, len(livres))) for i in livres}
        acima = {i for i in livres if parte[i] > teto}
        if not acima:
            for i in livres:
                ideais[i] = parte[i]
            break
        for i in acima:
            ideais[i] = teto
            restante -= teto
        livres -= acima
    return _fechar_centavos(centavos, ideais)


def distribuir_com_minimo(
    total: Decimal, scores: Sequence[Decimal], concentracao: Decimal, minimo: Decimal
) -> list[Decimal]:
    """Como `distribuir`, mas corta os menores scores para não espalhar migalhas."""
    escolhidos = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    while True:
        valores = distribuir(total, [scores[i] for i in escolhidos], concentracao)
        if len(escolhidos) <= 1 or min(valores) >= minimo:
            break
        escolhidos.pop()
    resultado = [ZERO] * len(scores)
    for i, valor in zip(escolhidos, valores, strict=True):
        resultado[i] = valor
    return resultado


def comprar_cotas(
    valores: Sequence[Decimal], precos: Sequence[Decimal], concentracao: Decimal
) -> tuple[list[int], Decimal]:
    """Troca valores por cotas inteiras e usa a sobra em mais cotas, começando por quem ficou
    mais longe do valor sugerido. Devolve as cotas e o que não coube."""
    total = sum(valores, ZERO)
    cotas = [int(v // p) for v, p in zip(valores, precos, strict=True)]
    sobra = total - sum((c * p for c, p in zip(cotas, precos, strict=True)), ZERO)
    teto = teto_efetivo(concentracao, len(valores)) * Fraction(total) if valores else Fraction(0)

    def cabe(i: int) -> bool:
        if not valores[i] or precos[i] > sobra:
            return False
        return cotas[i] == 0 or Fraction((cotas[i] + 1) * precos[i]) <= teto

    while candidatos := [i for i in range(len(valores)) if cabe(i)]:
        escolhido = max(candidatos, key=lambda i: valores[i] - cotas[i] * precos[i])
        cotas[escolhido] += 1
        sobra -= precos[escolhido]
    return cotas, sobra


@dataclass(frozen=True)
class Compra:
    valor_brl: Decimal
    valor_nativo: Decimal
    quantidade: Decimal | None  # None em ativos de valor manual


def calcular_compra(
    valor_brl: Decimal, preco: Decimal | None, cambio: Decimal | None, cotas_inteiras: bool
) -> Compra:
    """O que um valor em reais compra. `cambio` só vem para ativos em dólar."""
    nativo = valor_brl / cambio if cambio else valor_brl
    if preco is None:
        return Compra(valor_brl, nativo.quantize(Decimal("0.01")), None)
    if cotas_inteiras:
        cotas = nativo // preco
        gasto = (cotas * preco).quantize(Decimal("0.01"))
        return Compra((gasto * cambio).quantize(Decimal("0.01")) if cambio else gasto, gasto, cotas)
    quantidade = (nativo / preco).quantize(Decimal("0.00000001"), rounding=ROUND_DOWN)
    return Compra(valor_brl, nativo.quantize(Decimal("0.01")), quantidade)
