from decimal import Decimal

import pytest
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from alembic import command
from app.db import Base
from app.modelos import Ativo, Categoria, Tag, ValorManual
from app.modelos.enums import ModoPreco, Moeda, Subtipo
from scripts.seed import semear_categorias, semear_exemplos


def test_migracao_cria_todas_as_tabelas_e_desfaz(engine, alembic_cfg):
    assert set(Base.metadata.tables) <= set(inspect(engine).get_table_names())
    command.check(alembic_cfg)  # falha se os modelos divergirem das migrações
    command.downgrade(alembic_cfg, "base")
    assert set(inspect(engine).get_table_names()) == {"alembic_version"}


def test_seed_nao_duplica(sessao):
    for _ in range(2):
        semear_categorias(sessao)
        semear_exemplos(sessao)
        sessao.commit()
    contagem = [sessao.scalar(select(func.count()).select_from(m)) for m in (Categoria, Ativo, Tag, ValorManual)]
    assert contagem == [4, 6, 2, 1]
    assert sum(c.meta_percentual for c in sessao.scalars(select(Categoria))) == Decimal(100)


def test_seed_preserva_metas_editadas(sessao):
    semear_categorias(sessao)
    stocks = sessao.scalar(select(Categoria).where(Categoria.slug == "stocks"))
    stocks.meta_percentual = Decimal(40)
    sessao.commit()
    semear_categorias(sessao)
    sessao.commit()
    sessao.expire_all()
    assert stocks.meta_percentual == Decimal(40)


@pytest.mark.parametrize(
    "mudanca",
    [
        {"nota": Decimal("10.5")},
        {"nota": Decimal(-1)},
        {"quantidade": Decimal(-1)},
        {"ticker": None},
        {"modo_preco": ModoPreco.MANUAL},
        {"categoria_id": 999},
    ],
)
def test_banco_recusa_ativo_invalido(sessao, mudanca):
    semear_categorias(sessao)
    valido = dict(
        categoria_id=1, nome="A", ticker="A", subtipo=Subtipo.ACAO,
        modo_preco=ModoPreco.MERCADO, moeda=Moeda.USD, nota=Decimal(10),
    )
    sessao.add(Ativo(**valido))
    sessao.commit()
    sessao.add(Ativo(**valido | mudanca))
    with pytest.raises(IntegrityError):
        sessao.commit()
