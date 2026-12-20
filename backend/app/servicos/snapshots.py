"""Fotografia diária do patrimônio, que alimenta o gráfico e o rendimento."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.dominio.moeda import somar
from app.modelos import Ativo, Snapshot, SnapshotCategoria
from app.servicos import categorias
from app.servicos.avaliacao import Avaliador
from app.tipos import agora

FUSO = ZoneInfo("America/Sao_Paulo")


def hoje() -> date:
    return datetime.now(FUSO).date()


def registrar(sessao: Session) -> None:
    """Cria ou atualiza o registro de hoje. O último do dia é o que fica."""
    avaliador = Avaliador(sessao)
    if not avaliador.cambio:
        return  # sem câmbio não há total nas duas moedas
    ativos = list(sessao.scalars(select(Ativo).where(Ativo.arquivado_em.is_(None))))
    if not ativos and not sessao.scalar(select(exists().where(Snapshot.id.is_not(None)))):
        return  # o histórico começa no primeiro ativo, não em zero

    valores = {a.id: avaliador.valor(a) for a in ativos}
    conhecidos = [a for a in ativos if valores[a.id] is not None]
    total = somar(valores[a.id] for a in conhecidos)

    dia = hoje()
    snapshot = sessao.scalar(select(Snapshot).where(Snapshot.data == dia))
    if snapshot is None:
        snapshot = Snapshot(data=dia)
        sessao.add(snapshot)
    snapshot.total_brl, snapshot.total_usd = total.brl, total.usd
    snapshot.cambio = avaliador.cambio
    snapshot.incompleto = len(conhecidos) < len(ativos)
    snapshot.atualizado_em = agora()

    existentes = {c.categoria_id: c for c in snapshot.categorias}
    for categoria in categorias.listar(sessao):
        parcial = somar(valores[a.id] for a in conhecidos if a.categoria_id == categoria.id)
        linha = existentes.get(categoria.id)
        if linha is None:
            linha = SnapshotCategoria(categoria_id=categoria.id)
            snapshot.categorias.append(linha)
        linha.total_brl, linha.total_usd = parcial.brl, parcial.usd
    sessao.flush()


def ultimo_antes_de(sessao: Session, dia: date) -> Snapshot | None:
    return sessao.scalar(select(Snapshot).where(Snapshot.data < dia).order_by(Snapshot.data.desc()).limit(1))


def listar(sessao: Session) -> list[Snapshot]:
    return list(sessao.scalars(select(Snapshot).order_by(Snapshot.data)))
