from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.modelos.carteira import Ativo
from app.modelos.enums import StatusAporte, TipoFluxo, coluna_enum
from app.tipos import DataHoraUTC, DecimalExato, agora, tipo_cambio, tipo_dinheiro, tipo_preco, tipo_quantidade


class Aporte(Base):
    __tablename__ = "aportes"

    id: Mapped[int] = mapped_column(primary_key=True)
    chave_idempotencia: Mapped[str] = mapped_column(String(64), unique=True)
    hash_conteudo: Mapped[str] = mapped_column(String(64))
    data: Mapped[datetime] = mapped_column(DataHoraUTC(), default=agora, index=True)
    valor_total_brl: Mapped[Decimal] = mapped_column(tipo_dinheiro())
    cambio_usado: Mapped[Decimal] = mapped_column(tipo_cambio())
    status: Mapped[StatusAporte] = mapped_column(
        coluna_enum(StatusAporte, "status"), default=StatusAporte.CONFIRMADO
    )

    itens: Mapped[list["AporteItem"]] = relationship(back_populates="aporte", cascade="all, delete-orphan")


class AporteItem(Base):
    __tablename__ = "aporte_itens"

    id: Mapped[int] = mapped_column(primary_key=True)
    aporte_id: Mapped[int] = mapped_column(ForeignKey("aportes.id", ondelete="CASCADE"), index=True)
    ativo_id: Mapped[int] = mapped_column(ForeignKey("ativos.id"), index=True)
    valor_brl: Mapped[Decimal] = mapped_column(tipo_dinheiro())
    valor_nativo: Mapped[Decimal] = mapped_column(tipo_dinheiro())
    preco_usado: Mapped[Decimal | None] = mapped_column(tipo_preco())
    quantidade: Mapped[Decimal | None] = mapped_column(tipo_quantidade())
    score: Mapped[Decimal | None] = mapped_column(DecimalExato(5, 2))
    motivo: Mapped[str] = mapped_column(Text, default="")

    aporte: Mapped[Aporte] = relationship(back_populates="itens")
    ativo: Mapped[Ativo] = relationship()


class Fluxo(Base):
    """Dinheiro que entrou ou saiu. Descontado da variação para isolar o rendimento."""

    __tablename__ = "fluxos"

    id: Mapped[int] = mapped_column(primary_key=True)
    data: Mapped[datetime] = mapped_column(DataHoraUTC(), default=agora, index=True)
    ativo_id: Mapped[int] = mapped_column(ForeignKey("ativos.id", ondelete="CASCADE"), index=True)
    aporte_id: Mapped[int | None] = mapped_column(ForeignKey("aportes.id", ondelete="CASCADE"), index=True)
    tipo: Mapped[TipoFluxo] = mapped_column(coluna_enum(TipoFluxo, "tipo"))
    valor_brl: Mapped[Decimal] = mapped_column(tipo_dinheiro())
    valor_usd: Mapped[Decimal] = mapped_column(tipo_dinheiro())
