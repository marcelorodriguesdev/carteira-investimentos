"""Cadastra as categorias fixas e, com --exemplos, alguns ativos fictícios.

Pode rodar várias vezes: não duplica nem sobrescreve o que já existe.
"""

import argparse
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import fabrica_sessoes
from app.modelos import Ativo, Categoria, Tag, ValorManual
from app.modelos.enums import ModoPreco, Moeda, OrigemValor, Subtipo

CATEGORIAS = [
    ("stocks", "Stocks", "35", Moeda.USD, "azul"),
    ("renda-fixa-br", "Renda Fixa BR", "60", Moeda.BRL, "laranja"),
    ("cripto", "Cripto", "5", Moeda.USD, "roxo"),
    ("acoes-brasileiras", "Ações Brasileiras", "0", Moeda.BRL, "verde"),
]

TAGS = {"Corretora Exemplo": "azul", "Banco Exemplo": "laranja"}

# (categoria, nome, ticker, subtipo, quantidade, nota, tag). Posições inventadas.
DE_MERCADO = [
    ("stocks", "Vanguard S&P 500 ETF", "VOO", Subtipo.ETF, "2", "9", "Corretora Exemplo"),
    ("stocks", "Apple", "AAPL", Subtipo.ACAO, "0", "8", None),
    ("cripto", "Bitcoin", "BTC-USD", Subtipo.CRIPTO, "0.01", "7", "Corretora Exemplo"),
    ("acoes-brasileiras", "Petrobras PN", "PETR4.SA", Subtipo.ACAO, "10", "6", "Corretora Exemplo"),
    ("acoes-brasileiras", "CSHG Logística", "HGLG11.SA", Subtipo.FII, "0", None, None),
]


def semear_categorias(sessao: Session) -> None:
    # Só em banco vazio: uma categoria avulsa quebraria a soma de 100%.
    if sessao.scalar(select(func.count()).select_from(Categoria)):
        return
    for ordem, (slug, nome, meta, moeda, cor) in enumerate(CATEGORIAS, start=1):
        sessao.add(
            Categoria(slug=slug, nome=nome, meta_percentual=Decimal(meta), moeda_base=moeda, cor=cor, ordem=ordem)
        )
    sessao.flush()


def semear_exemplos(sessao: Session) -> bool:
    """Só em carteira vazia, para nunca misturar exemplos com dados reais."""
    if sessao.scalar(select(func.count()).select_from(Ativo)):
        return False
    categorias = {c.slug: c for c in sessao.scalars(select(Categoria))}
    tags = {t.nome: t for t in sessao.scalars(select(Tag))}
    for nome, cor in TAGS.items():
        if nome not in tags:
            tags[nome] = Tag(nome=nome, cor=cor)

    for slug, nome, ticker, subtipo, qtd, nota, tag in DE_MERCADO:
        categoria = categorias[slug]
        sessao.add(
            Ativo(
                categoria=categoria, nome=nome, ticker=ticker, subtipo=subtipo,
                modo_preco=ModoPreco.MERCADO, quantidade=Decimal(qtd), moeda=categoria.moeda_base,
                nota=Decimal(nota) if nota else None, ativo_em_watchlist=Decimal(qtd) == 0,
                tags=[tags[tag]] if tag else [],
            )
        )
    valor = Decimal("5000.00")
    sessao.add(
        Ativo(
            categoria=categorias["renda-fixa-br"], nome="Tesouro Selic (exemplo)",
            subtipo=Subtipo.RENDA_FIXA, modo_preco=ModoPreco.MANUAL, valor_atual_manual=valor,
            valor_aplicado=valor, moeda=Moeda.BRL, nota=Decimal(8), indexador="Selic", vencimento="2031",
            tags=[tags["Banco Exemplo"]],
            valores_manuais=[ValorManual(valor=valor, origem=OrigemValor.CADASTRO)],
        )
    )
    return True


def main() -> None:
    opcoes = argparse.ArgumentParser(description=__doc__)
    opcoes.add_argument("--exemplos", action="store_true")
    args = opcoes.parse_args()
    with fabrica_sessoes().begin() as sessao:
        semear_categorias(sessao)
        if args.exemplos and not semear_exemplos(sessao):
            print("Já existem ativos cadastrados; exemplos não foram adicionados.")


if __name__ == "__main__":
    main()
