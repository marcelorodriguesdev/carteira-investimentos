"""Registra dinheiro que entra e sai, para o rendimento não se confundir com aporte."""

from decimal import Decimal

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.dominio.moeda import nas_duas_moedas
from app.modelos import Ativo, Fluxo
from app.modelos.enums import TipoFluxo
from app.servicos.avaliacao import Avaliador


def tem_fluxo(sessao: Session, ativo_id: int) -> bool:
    return bool(sessao.scalar(select(exists().where(Fluxo.ativo_id == ativo_id))))


def registrar(
    sessao: Session, ativo: Ativo, tipo: TipoFluxo, valor_nativo: Decimal | None, cambio: Decimal | None
) -> None:
    """Sem preço ou câmbio não há o que gravar: `registrar_pendentes` completa depois."""
    if not valor_nativo or not cambio:
        return
    valor = nas_duas_moedas(valor_nativo, ativo.moeda, cambio)
    sessao.add(Fluxo(ativo_id=ativo.id, tipo=tipo, valor_brl=valor.brl, valor_usd=valor.usd))


def registrar_pendentes(sessao: Session) -> None:
    """Grava a entrada de ativos que só agora têm preço e câmbio para serem avaliados."""
    avaliador = Avaliador(sessao)
    sem_fluxo = select(Ativo).where(
        Ativo.arquivado_em.is_(None), ~exists().where(Fluxo.ativo_id == Ativo.id)
    )
    for ativo in sessao.scalars(sem_fluxo):
        registrar(sessao, ativo, TipoFluxo.CADASTRO, avaliador.valor_nativo(ativo), avaliador.cambio)
