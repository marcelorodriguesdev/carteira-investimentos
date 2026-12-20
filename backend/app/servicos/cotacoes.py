from dataclasses import dataclass, field
from datetime import datetime, timedelta
from threading import Lock

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.erros import ErroDominio
from app.mercado.base import TICKER_CAMBIO, DadosCotacao, MarketDataProvider, MotivoFalha
from app.modelos import Ativo, Cotacao
from app.modelos.enums import ModoPreco, Moeda
from app.servicos import fluxos, snapshots
from app.tipos import agora

VALIDADE = timedelta(minutes=15)

_uma_por_vez = Lock()


@dataclass
class ResultadoAtualizacao:
    atualizado_em: datetime | None
    falhas: list[dict] = field(default_factory=list)


def _salvar(sessao: Session, dados: DadosCotacao) -> bool:
    """Grava no cache. Recusa moedas que o app não trabalha."""
    if dados.moeda not in list(Moeda):
        return False
    sessao.merge(
        Cotacao(
            ticker=dados.ticker, preco=dados.preco, moeda=Moeda(dados.moeda),
            fechamento_anterior=dados.fechamento_anterior, atualizado_em=agora(),
        )
    )
    return True


def atualizar(sessao: Session, provedor: MarketDataProvider, forcar: bool) -> ResultadoAtualizacao:
    """Renova o que venceu. Se a fonte falhar, o preço salvo continua valendo."""
    with _uma_por_vez:  # duas abas abertas não dobram os pedidos ao Yahoo
        em_uso = {
            TICKER_CAMBIO,
            *sessao.scalars(
                select(Ativo.ticker).where(
                    Ativo.modo_preco == ModoPreco.MERCADO, Ativo.arquivado_em.is_(None)
                )
            ),
        }
        salvas = {c.ticker: c for c in sessao.scalars(select(Cotacao).where(Cotacao.ticker.in_(em_uso)))}
        limite = agora() - VALIDADE
        vencidos = sorted(
            t for t in em_uso if forcar or t not in salvas or salvas[t].atualizado_em <= limite
        )
        falhas = []
        for ticker, resultado in provedor.cotacoes(vencidos).items():
            if isinstance(resultado, MotivoFalha):
                falhas.append({"ticker": ticker, "motivo": resultado})
            elif not _salvar(sessao, resultado):
                falhas.append({"ticker": ticker, "motivo": MotivoFalha.NAO_ENCONTRADO})
        sessao.flush()
        fluxos.registrar_pendentes(sessao)
        snapshots.registrar(sessao)
        sessao.commit()
        recente = max(
            sessao.scalars(select(Cotacao.atualizado_em).where(Cotacao.ticker.in_(em_uso))), default=None
        )
        return ResultadoAtualizacao(recente, falhas)


def consultar(sessao: Session, provedor: MarketDataProvider, ticker: str, moeda: Moeda) -> DadosCotacao:
    """Confere um ticker no Yahoo durante o cadastro."""
    resultado = provedor.cotacoes([ticker])[ticker]
    if resultado == MotivoFalha.INDISPONIVEL:
        raise ErroDominio("O Yahoo não respondeu agora. Tente de novo em instantes", 503)
    if resultado == MotivoFalha.NAO_ENCONTRADO:
        raise ErroDominio(f"Não encontrei {ticker} no Yahoo", 404)
    _conferir_moeda(ticker, resultado.moeda, moeda)
    _salvar(sessao, resultado)
    return resultado


def _conferir_moeda(ticker: str, cotada: str, esperada: Moeda) -> None:
    if cotada != esperada:
        raise ErroDominio(f"{ticker} é cotado em {cotada}, mas esta categoria usa {esperada}")


def exigir_ticker(
    sessao: Session, provedor: MarketDataProvider, ticker: str, moeda: Moeda,
    tem_preco_manual: bool, aceitar_sem_resposta: bool,
) -> None:
    """Valida o ticker ao salvar. Com preço manual, o Yahoo não precisa conhecê-lo."""
    salva = sessao.get(Cotacao, ticker)
    if salva is not None:
        _conferir_moeda(ticker, salva.moeda, moeda)
        return
    try:
        consultar(sessao, provedor, ticker, moeda)
    except ErroDominio as erro:
        sem_resposta = erro.status == 503 and (aceitar_sem_resposta or tem_preco_manual)
        desconhecido = erro.status == 404 and tem_preco_manual
        if not (sem_resposta or desconhecido):
            raise
