from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Column, ForeignKey, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.modelos.enums import ModoPreco, Moeda, OrigemValor, Subtipo, coluna_enum
from app.tipos import DataHoraUTC, DecimalExato, agora, tipo_dinheiro, tipo_percentual, tipo_preco, tipo_quantidade

ativo_tags = Table(
    "ativo_tags",
    Base.metadata,
    Column("ativo_id", ForeignKey("ativos.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True, index=True),
)


class Categoria(Base):
    __tablename__ = "categorias"
    # CAST: no SQLite os decimais são texto, e texto não se compara com número.
    __table_args__ = (CheckConstraint("CAST(meta_percentual AS NUMERIC) BETWEEN 0 AND 100", name="meta"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(40), unique=True)
    nome: Mapped[str] = mapped_column(String(80))
    meta_percentual: Mapped[Decimal] = mapped_column(tipo_percentual())
    moeda_base: Mapped[Moeda] = mapped_column(coluna_enum(Moeda, "moeda_base"))
    cor: Mapped[str] = mapped_column(String(20))
    ordem: Mapped[int]

    ativos: Mapped[list["Ativo"]] = relationship(back_populates="categoria")


class Ativo(Base):
    __tablename__ = "ativos"
    __table_args__ = (
        CheckConstraint("nota IS NULL OR CAST(nota AS NUMERIC) BETWEEN 0 AND 10", name="nota"),
        CheckConstraint("CAST(quantidade AS NUMERIC) >= 0", name="quantidade"),
        CheckConstraint("modo_preco = 'manual' OR ticker IS NOT NULL", name="ticker_mercado"),
        CheckConstraint("modo_preco = 'mercado' OR valor_atual_manual IS NOT NULL", name="valor_manual"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categorias.id"), index=True)
    nome: Mapped[str] = mapped_column(String(120))
    ticker: Mapped[str | None] = mapped_column(String(30), index=True)
    subtipo: Mapped[Subtipo] = mapped_column(coluna_enum(Subtipo, "subtipo"))
    modo_preco: Mapped[ModoPreco] = mapped_column(coluna_enum(ModoPreco, "modo_preco"))
    quantidade: Mapped[Decimal] = mapped_column(tipo_quantidade(), default=Decimal(0))
    valor_atual_manual: Mapped[Decimal | None] = mapped_column(tipo_dinheiro())
    preco_manual: Mapped[Decimal | None] = mapped_column(tipo_preco())
    moeda: Mapped[Moeda] = mapped_column(coluna_enum(Moeda, "moeda"))
    nota: Mapped[Decimal | None] = mapped_column(DecimalExato(4, 2))
    ativo_em_watchlist: Mapped[bool] = mapped_column(default=False)
    valor_aplicado: Mapped[Decimal | None] = mapped_column(tipo_dinheiro())
    vencimento: Mapped[str | None] = mapped_column(String(60))
    indexador: Mapped[str | None] = mapped_column(String(60))
    arquivado_em: Mapped[datetime | None] = mapped_column(DataHoraUTC())
    atualizado_em: Mapped[datetime] = mapped_column(DataHoraUTC(), default=agora, onupdate=agora)

    categoria: Mapped[Categoria] = relationship(back_populates="ativos")
    tags: Mapped[list["Tag"]] = relationship(secondary=ativo_tags, back_populates="ativos")
    valores_manuais: Mapped[list["ValorManual"]] = relationship(
        back_populates="ativo", cascade="all, delete-orphan", order_by="ValorManual.data"
    )


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(40), unique=True)
    cor: Mapped[str] = mapped_column(String(20))

    ativos: Mapped[list[Ativo]] = relationship(secondary=ativo_tags, back_populates="tags")


class ValorManual(Base):
    __tablename__ = "valores_manuais"

    id: Mapped[int] = mapped_column(primary_key=True)
    ativo_id: Mapped[int] = mapped_column(ForeignKey("ativos.id", ondelete="CASCADE"), index=True)
    data: Mapped[datetime] = mapped_column(DataHoraUTC(), default=agora)
    valor: Mapped[Decimal] = mapped_column(tipo_dinheiro())
    origem: Mapped[OrigemValor] = mapped_column(coluna_enum(OrigemValor, "origem"))

    ativo: Mapped[Ativo] = relationship(back_populates="valores_manuais")
