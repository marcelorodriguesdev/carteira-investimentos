from decimal import Decimal

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session, selectinload

from app.erros import ErroDominio, nao_encontrado
from app.esquemas.ativos import AtivoEdicao, AtivoNovo
from app.modelos import AporteItem, Ativo, Categoria, Fluxo, Tag, ValorManual
from app.modelos.enums import ModoPreco, OrigemValor, Subtipo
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
        if dados.ticker or dados.quantidade:
            raise ErroDominio("Ativo de valor manual não usa ticker nem quantidade")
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
        "nome", "subtipo", "quantidade", "nota", "ativo_em_watchlist",
        "valor_aplicado", "vencimento", "indexador",
    ):
        setattr(ativo, campo, getattr(dados, campo))


def criar(sessao: Session, dados: AtivoNovo) -> Ativo:
    manual = dados.modo_preco == ModoPreco.MANUAL
    if manual != (dados.valor_atual_manual is not None):
        raise ErroDominio("Informe o valor atual" if manual else "Ativo de mercado não usa valor manual")
    ativo = Ativo(modo_preco=dados.modo_preco, valor_atual_manual=dados.valor_atual_manual)
    with sessao.no_autoflush:
        _aplicar(sessao, ativo, dados)
    if manual:
        ativo.valores_manuais.append(
            ValorManual(valor=dados.valor_atual_manual, origem=OrigemValor.CADASTRO)
        )
    sessao.add(ativo)
    sessao.commit()
    return ativo


def editar(sessao: Session, ativo_id: int, dados: AtivoEdicao) -> Ativo:
    ativo = obter(sessao, ativo_id)
    with sessao.no_autoflush:
        _aplicar(sessao, ativo, dados)
    sessao.commit()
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
        ativo.arquivado_em = agora()
    else:
        sessao.delete(ativo)
    sessao.commit()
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
    sessao.add(ValorManual(ativo_id=ativo_id, valor=valor, origem=origem))
    _definir_valor(ativo, valor)
    sessao.commit()
    return ativo


def desfazer_valor(sessao: Session, ativo_id: int, valor_id: int) -> Ativo:
    """Remove a atualização mais recente. Recebe o id para um clique duplo não apagar duas."""
    ativo = _obter_manual(sessao, ativo_id)
    valores = listar_valores(sessao, ativo_id)
    if valores[0].id != valor_id:
        raise ErroDominio("Só a última atualização pode ser desfeita", 409)
    if len(valores) == 1:
        raise ErroDominio("O valor do cadastro não pode ser desfeito", 409)
    sessao.delete(valores[0])
    _definir_valor(ativo, valores[1].valor)
    sessao.commit()
    return ativo


def _definir_valor(ativo: Ativo, valor: Decimal) -> None:
    ativo.valor_atual_manual = valor
    ativo.atualizado_em = agora()  # registra a conferência mesmo se o valor não mudou
    if valor:
        ativo.ativo_em_watchlist = False
