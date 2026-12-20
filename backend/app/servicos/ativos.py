from decimal import Decimal

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session, selectinload

from app.erros import ErroDominio, nao_encontrado
from app.esquemas.ativos import AtivoEdicao, AtivoNovo
from app.mercado.base import MarketDataProvider
from app.modelos import Aporte, AporteItem, Ativo, Categoria, Fluxo, Tag, ValorManual
from app.modelos.enums import ModoPreco, OrigemValor, StatusAporte, Subtipo, TipoFluxo
from app.servicos import cotacoes, fluxos, snapshots
from app.servicos.avaliacao import Avaliador
from app.tipos import agora

SUBTIPOS = {
    "stocks": {Subtipo.ACAO, Subtipo.ETF},
    "renda-fixa-br": {Subtipo.RENDA_FIXA},
    "cripto": {Subtipo.CRIPTO},
    "acoes-brasileiras": {Subtipo.ACAO, Subtipo.FII, Subtipo.ETF},
}


def normalizar_ticker(ticker: str, slug: str) -> str:
    """Completa o sufixo do Yahoo: petr4 vira PETR4.SA e btc vira BTC-USD."""
    ticker = ticker.strip().upper()
    if slug == "acoes-brasileiras" and not ticker.endswith(".SA"):
        return f"{ticker}.SA"
    if slug == "cripto" and "-" not in ticker:
        return f"{ticker}-USD"
    return ticker


def listar(sessao: Session) -> list[Ativo]:
    ativos = sessao.scalars(
        select(Ativo).where(Ativo.arquivado_em.is_(None)).options(selectinload(Ativo.tags))
    )
    return sorted(ativos, key=lambda a: a.nome.casefold())


def obter(sessao: Session, ativo_id: int) -> Ativo:
    ativo = sessao.get(Ativo, ativo_id)
    if ativo is None or ativo.arquivado_em is not None:
        raise nao_encontrado("Ativo")
    return ativo


def _aplicar(sessao: Session, ativo: Ativo, dados: AtivoEdicao) -> None:
    """Valida e copia os campos comuns a criação e edição."""
    categoria = sessao.get(Categoria, dados.categoria_id)
    if categoria is None:
        raise nao_encontrado("Categoria")
    if dados.subtipo not in SUBTIPOS[categoria.slug]:
        raise ErroDominio(f"Esse tipo de ativo não pertence a {categoria.nome}")
    if ativo.moeda and ativo.moeda != categoria.moeda_base:
        raise ErroDominio("Não é possível mover o ativo para uma categoria de outra moeda")

    if ativo.modo_preco == ModoPreco.MERCADO:
        if categoria.slug == "renda-fixa-br":
            raise ErroDominio("Renda fixa usa valor manual")
        if not dados.ticker:
            raise ErroDominio("Informe o ticker")
        ticker = normalizar_ticker(dados.ticker, categoria.slug)
        repetido = sessao.scalar(
            select(Ativo.nome).where(
                Ativo.ticker == ticker, Ativo.arquivado_em.is_(None), Ativo.id != (ativo.id or 0)
            )
        )
        if repetido:
            raise ErroDominio(f"{ticker} já está na carteira como {repetido}", 409)
        posicao = dados.quantidade
    else:
        if dados.ticker or dados.quantidade or dados.preco_manual:
            raise ErroDominio("Ativo de valor manual não usa ticker, quantidade nem preço")
        ticker = None
        posicao = ativo.valor_atual_manual
    if dados.ativo_em_watchlist and posicao:
        raise ErroDominio("Só um ativo sem posição pode ficar na lista de observação")

    tag_ids = set(dados.tag_ids)
    tags = list(sessao.scalars(select(Tag).where(Tag.id.in_(tag_ids))))
    if len(tags) != len(tag_ids):
        raise nao_encontrado("Tag")

    ativo.categoria = categoria
    ativo.moeda = categoria.moeda_base
    ativo.ticker = ticker
    ativo.tags = tags
    for campo in (
        "nome", "subtipo", "quantidade", "preco_manual", "nota", "ativo_em_watchlist",
        "valor_aplicado", "vencimento", "indexador",
    ):
        setattr(ativo, campo, getattr(dados, campo))


def concluir(sessao: Session) -> None:
    """Encerra toda alteração de posição: completa os fluxos e refaz o registro de hoje."""
    sessao.flush()
    fluxos.registrar_pendentes(sessao)
    snapshots.registrar(sessao)
    sessao.commit()


def criar(sessao: Session, provedor: MarketDataProvider, dados: AtivoNovo) -> Ativo:
    manual = dados.modo_preco == ModoPreco.MANUAL
    if manual != (dados.valor_atual_manual is not None):
        raise ErroDominio("Informe o valor atual" if manual else "Ativo de mercado não usa valor manual")
    ativo = Ativo(modo_preco=dados.modo_preco, valor_atual_manual=dados.valor_atual_manual)
    with sessao.no_autoflush:
        _aplicar(sessao, ativo, dados)
        if not manual:
            cotacoes.exigir_ticker(
                sessao, provedor, ativo.ticker, ativo.moeda,
                tem_preco_manual=ativo.preco_manual is not None, aceitar_sem_resposta=True,
            )
    if manual:
        ativo.valores_manuais.append(
            ValorManual(valor=dados.valor_atual_manual, origem=OrigemValor.CADASTRO)
        )
    sessao.add(ativo)
    sessao.flush()
    concluir(sessao)
    return ativo


def editar(sessao: Session, provedor: MarketDataProvider, ativo_id: int, dados: AtivoEdicao) -> Ativo:
    ativo = obter(sessao, ativo_id)
    avaliador = Avaliador(sessao)
    ticker_antes, quantidade_antes = ativo.ticker, ativo.quantidade
    valor_antes = avaliador.valor_nativo(ativo)
    tinha_preco = avaliador.preco(ativo) is not None

    with sessao.no_autoflush:
        _aplicar(sessao, ativo, dados)
        if ativo.modo_preco == ModoPreco.MERCADO:
            trocou_ticker = ativo.ticker != ticker_antes
            if trocou_ticker:
                cotacoes.exigir_ticker(
                    sessao, provedor, ativo.ticker, ativo.moeda,
                    tem_preco_manual=ativo.preco_manual is not None,
                    # Com posição, trocar por um ticker sem preço faria o patrimônio sumir.
                    aceitar_sem_resposta=not quantidade_antes,
                )
    sessao.flush()

    if ativo.modo_preco == ModoPreco.MERCADO:
        avaliador = Avaliador(sessao)
        preco = avaliador.preco(ativo)
        if preco is None and tinha_preco and ativo.quantidade:
            raise ErroDominio("O Yahoo ainda não tem preço para este ativo. Mantenha o preço manual", 409)
        if fluxos.tem_fluxo(sessao, ativo.id) and preco:
            # Só a mudança de posição é dinheiro novo; mudança de preço é rendimento.
            if trocou_ticker:
                entrada = ativo.quantidade * preco.valor - (valor_antes or 0)
            else:
                entrada = (ativo.quantidade - quantidade_antes) * preco.valor
            fluxos.registrar(sessao, ativo, TipoFluxo.AJUSTE, entrada, avaliador.cambio)
    concluir(sessao)
    return ativo


def remover(sessao: Session, ativo_id: int) -> str:
    """Apaga o ativo, ou só arquiva quando há histórico que depende dele."""
    ativo = obter(sessao, ativo_id)
    tem_historico = sessao.scalar(
        select(
            exists().where(AporteItem.ativo_id == ativo_id)
            | exists().where(Fluxo.ativo_id == ativo_id)
            | (
                select(func.count()).where(ValorManual.ativo_id == ativo_id).scalar_subquery() > 1
            )
        )
    )
    if tem_historico:
        avaliador = Avaliador(sessao)
        fluxos.registrar(
            sessao, ativo, TipoFluxo.REMOCAO, -(avaliador.valor_nativo(ativo) or 0), avaliador.cambio
        )
        ativo.arquivado_em = agora()
    else:
        sessao.delete(ativo)
    concluir(sessao)
    return "arquivado" if tem_historico else "apagado"


def _obter_manual(sessao: Session, ativo_id: int) -> Ativo:
    ativo = obter(sessao, ativo_id)
    if ativo.modo_preco != ModoPreco.MANUAL:
        raise ErroDominio("Este ativo não usa valor manual")
    return ativo


def listar_valores(sessao: Session, ativo_id: int) -> list[ValorManual]:
    """Mais recente primeiro. O id desempata registros do mesmo instante."""
    _obter_manual(sessao, ativo_id)
    return list(
        sessao.scalars(
            select(ValorManual)
            .where(ValorManual.ativo_id == ativo_id)
            .order_by(ValorManual.data.desc(), ValorManual.id.desc())
        )
    )


def atualizar_valor(sessao: Session, ativo_id: int, valor: Decimal, movimentacao: bool) -> Ativo:
    ativo = _obter_manual(sessao, ativo_id)
    if not movimentacao:
        origem = OrigemValor.RENDIMENTO
    elif valor == ativo.valor_atual_manual:
        raise ErroDominio("O valor não mudou, então não houve aporte nem resgate")
    else:
        origem = OrigemValor.APORTE if valor > ativo.valor_atual_manual else OrigemValor.RESGATE
    diferenca = valor - ativo.valor_atual_manual
    sessao.add(ValorManual(ativo_id=ativo_id, valor=valor, origem=origem))
    _definir_valor(ativo, valor)
    if movimentacao and fluxos.tem_fluxo(sessao, ativo_id):
        fluxos.registrar(sessao, ativo, TipoFluxo(origem.value), diferenca, Avaliador(sessao).cambio)
    concluir(sessao)
    return ativo


def desfazer_valor(sessao: Session, ativo_id: int, valor_id: int) -> Ativo:
    """Remove a atualização mais recente. Recebe o id para um clique duplo não apagar duas."""
    ativo = _obter_manual(sessao, ativo_id)
    valores = listar_valores(sessao, ativo_id)
    if valores[0].id != valor_id:
        raise ErroDominio("Só a última atualização pode ser desfeita", 409)
    if len(valores) == 1:
        raise ErroDominio("O valor do cadastro não pode ser desfeito", 409)
    desfeito, anterior = valores[0], valores[1]
    if sessao.scalar(
        select(
            exists().where(
                AporteItem.ativo_id == ativo_id, AporteItem.aporte_id == Aporte.id,
                Aporte.data == desfeito.data, Aporte.status == StatusAporte.CONFIRMADO,
            )
        )
    ):
        raise ErroDominio("Este valor veio de um aporte. Desfaça o aporte no histórico", 409)
    if desfeito.origem in (OrigemValor.APORTE, OrigemValor.RESGATE) and fluxos.tem_fluxo(sessao, ativo_id):
        # Compensa em vez de apagar o fluxo: snapshots já gravados contavam com ele.
        fluxos.registrar(
            sessao, ativo, TipoFluxo.AJUSTE, anterior.valor - desfeito.valor, Avaliador(sessao).cambio
        )
    sessao.delete(desfeito)
    _definir_valor(ativo, anterior.valor)
    concluir(sessao)
    return ativo


def _definir_valor(ativo: Ativo, valor: Decimal) -> None:
    ativo.valor_atual_manual = valor
    ativo.atualizado_em = agora()  # registra a conferência mesmo se o valor não mudou
    if valor:
        ativo.ativo_em_watchlist = False
