"""Cache dos indicadores das empresas. Mudam devagar, então valem por um dia."""

from datetime import timedelta
from threading import Lock

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dominio.fundamentos import Fundamentos
from app.mercado.base import MarketDataProvider, MotivoFalha
from app.modelos import Ativo, Fundamento
from app.modelos.enums import ModoPreco
from app.tipos import agora

VALIDADE = timedelta(hours=24)

_uma_por_vez = Lock()


def atualizar(sessao: Session, provedor: MarketDataProvider) -> None:
    """Renova o que venceu. Se a fonte falhar, valem os dados salvos."""
    with _uma_por_vez:
        em_uso = set(
            sessao.scalars(
                select(Ativo.ticker).where(
                    Ativo.modo_preco == ModoPreco.MERCADO, Ativo.arquivado_em.is_(None)
                )
            )
        )
        limite = agora() - VALIDADE
        validos = set(sessao.scalars(select(Fundamento.ticker).where(Fundamento.atualizado_em > limite)))
        for ticker, resultado in provedor.fundamentos(sorted(em_uso - validos)).items():
            if not isinstance(resultado, MotivoFalha):
                sessao.merge(Fundamento(ticker=ticker, metricas=resultado.para_json(), atualizado_em=agora()))
        sessao.commit()


def listar(sessao: Session) -> dict[str, Fundamentos]:
    return {f.ticker: Fundamentos.de_json(f.metricas) for f in sessao.scalars(select(Fundamento))}
