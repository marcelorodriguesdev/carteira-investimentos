import datetime as dt
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.tipos import DataHoraUTC, tipo_cambio, tipo_dinheiro


class Snapshot(Base):
    __tablename__ = "snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    data: Mapped[dt.date] = mapped_column(unique=True)
    total_brl: Mapped[Decimal] = mapped_column(tipo_dinheiro())
    total_usd: Mapped[Decimal] = mapped_column(tipo_dinheiro())
    cambio: Mapped[Decimal] = mapped_column(tipo_cambio())
    incompleto: Mapped[bool] = mapped_column(default=False)
    # Separa os fluxos já incluídos no total dos que vieram depois, no mesmo dia.
    atualizado_em: Mapped[dt.datetime] = mapped_column(DataHoraUTC())

    categorias: Mapped[list["SnapshotCategoria"]] = relationship(
        back_populates="snapshot", cascade="all, delete-orphan"
    )


class SnapshotCategoria(Base):
    __tablename__ = "snapshot_categorias"

    snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("snapshots.id", ondelete="CASCADE"), primary_key=True
    )
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categorias.id"), primary_key=True, index=True)
    total_brl: Mapped[Decimal] = mapped_column(tipo_dinheiro())
    total_usd: Mapped[Decimal] = mapped_column(tipo_dinheiro())

    snapshot: Mapped[Snapshot] = relationship(back_populates="categorias")


class Configuracao(Base):
    __tablename__ = "configuracoes"

    chave: Mapped[str] = mapped_column(String(60), primary_key=True)
    valor: Mapped[Any] = mapped_column(JSON)
