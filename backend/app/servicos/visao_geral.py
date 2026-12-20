from collections import defaultdict
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dominio.moeda import ZERO, Valor, percentual, somar
from app.dominio.rendimento import calcular
from app.modelos import Fluxo, Snapshot
from app.servicos import carteira, categorias, snapshots

DESTAQUES = 3


def _entradas(fluxos: list[Fluxo], base: Snapshot | None) -> Valor:
    """Soma o que entrou depois da base. Compara o instante, não o dia: um aporte feito
    depois do último registro do dia ainda não estava no total registrado."""
    return somar(
        Valor(f.valor_brl, f.valor_usd) for f in fluxos if base is None or f.data > base.atualizado_em
    )


def _variacoes(sessao: Session, total: Valor, tem_cambio: bool) -> dict:
    fluxos = list(sessao.scalars(select(Fluxo).order_by(Fluxo.data)))
    dia = snapshots.hoje()
    bases = {
        "dia": snapshots.ultimo_antes_de(sessao, dia),
        "mes": snapshots.ultimo_antes_de(sessao, dia.replace(day=1)),
        # Toda posição entrou por um fluxo, então o início parte do zero.
        "inicio": None,
    }
    inicio = fluxos[0].data.astimezone(snapshots.FUSO).date() if fluxos else None
    resultado = {}
    for nome, base in bases.items():
        valor_base = Valor(base.total_brl, base.total_usd) if base else ZERO
        # Sem câmbio os fluxos ainda não foram gravados: tudo pareceria rendimento.
        entradas = _entradas(fluxos, base) if tem_cambio else Valor(None, None)
        variacao = calcular(total, valor_base, entradas)
        resultado[nome] = {
            "desde": base.data if base else inicio,
            "rendimento": variacao.rendimento,
            "percentual": Valor(variacao.percentual_brl, variacao.percentual_usd),
            "crescimento": variacao.crescimento,
        }
    return resultado


def _movimentos(linhas: list[dict]) -> tuple[list[dict], list[dict]]:
    """Maiores altas e baixas do último pregão, entre os ativos com posição."""
    itens = []
    for linha in linhas:
        ativo, variacao = linha["ativo"], linha["variacao_pregao"]
        if ativo.quantidade and variacao:
            itens.append({"ativo_id": ativo.id, "nome": ativo.nome, "ticker": ativo.ticker, "percentual": variacao})
    itens.sort(key=lambda i: i["percentual"], reverse=True)
    altas = [i for i in itens if i["percentual"] > 0][:DESTAQUES]
    baixas = [i for i in reversed(itens) if i["percentual"] < 0][:DESTAQUES]
    return altas, baixas


def _repartir(valor: Decimal | None, partes: int) -> list[Decimal | None]:
    """Divide por igual sem perder centavos."""
    if valor is None:
        return [None] * partes
    inteiros, resto = divmod(int(valor * 100), partes)
    return [Decimal(inteiros + (i < resto)) / 100 for i in range(partes)]


def _por_tag(linhas: list[dict], total: Valor) -> list[dict]:
    """Um ativo com várias tags é repartido entre elas, para a soma continuar em 100%."""
    parcelas = defaultdict(list)
    tags = {}
    for linha in linhas:
        valor = linha["valor"]
        if valor is None or valor == ZERO:
            continue
        do_ativo = linha["ativo"].tags or [None]
        fatias = zip(_repartir(valor.brl, len(do_ativo)), _repartir(valor.usd, len(do_ativo)), strict=True)
        for tag, (brl, usd) in zip(do_ativo, fatias, strict=True):
            chave = tag.id if tag else None
            tags[chave] = tag
            parcelas[chave].append(Valor(brl, usd))
    resultado = [
        {"tag": tags[chave], "total": (soma := somar(valores)), "percentual": percentual(soma, total)}
        for chave, valores in parcelas.items()
    ]
    return sorted(resultado, key=lambda r: (r["tag"] is None, -(r["percentual"] or 0)))


def montar(sessao: Session) -> dict:
    dados = carteira.montar(sessao)
    metas = {c.id: c.meta_percentual for c in categorias.listar(sessao)}
    altas, baixas = _movimentos(dados["linhas"])
    return {
        **{k: dados[k] for k in ("total", "cambio", "cotacoes_em", "sem_preco")},
        "total_ativos": len(dados["linhas"]),
        "variacoes": _variacoes(sessao, dados["total"], dados["cambio"] is not None),
        "categorias": [
            {
                **c,
                "meta": metas[c["categoria_id"]],
                "desvio": None if c["percentual"] is None else c["percentual"] - metas[c["categoria_id"]],
            }
            for c in dados["categorias"]
        ],
        "altas": altas,
        "baixas": baixas,
        "tags": _por_tag(dados["linhas"], dados["total"]),
        "evolucao": [
            {"data": s.data, "brl": s.total_brl, "usd": s.total_usd} for s in snapshots.listar(sessao)
        ],
    }
