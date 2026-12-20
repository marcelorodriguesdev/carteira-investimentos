from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.modelos.enums import Moeda, coluna_enum
from app.tipos import DataHoraUTC, agora, tipo_preco


class Cotacao(Base):
    """Cache de preços. O câmbio USD/BRL fica aqui como ticker BRL=X."""

    __tablename__ = "cotacoes"

    ticker: Mapped[str] = mapped_column(String(30), primary_key=True)
    preco: Mapped[Decimal] = mapped_column(tipo_preco())
    moeda: Mapped[Moeda] = mapped_column(coluna_enum(Moeda, "moeda"))
    fechamento_anterior: Mapped[Decimal | None] = mapped_column(tipo_preco())
    atualizado_em: Mapped[datetime] = mapped_column(DataHoraUTC(), default=agora)


class Fundamento(Base):
    __tablename__ = "fundamentos"

    ticker: Mapped[str] = mapped_column(String(30), primary_key=True)
    metricas: Mapped[dict[str, Any]] = mapped_column(JSON)
    atualizado_em: Mapped[datetime] = mapped_column(DataHoraUTC(), default=agora)
