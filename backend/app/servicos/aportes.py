"""Revisa, confirma e desfaz aportes."""

import hashlib
import json
from decimal import Decimal
from threading import Lock

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.dominio.alocacao import Compra, calcular_compra
from app.dominio.moeda import centavos
from app.erros import ErroDominio, nao_encontrado
from app.esquemas.aportes import AporteNovo, ItemNovo, RevisaoEntrada
from app.modelos import Aporte, AporteItem, Ativo, Fluxo, ValorManual
from app.modelos.enums import ModoPreco, Moeda, OrigemValor, StatusAporte, TipoFluxo
from app.servicos import configuracoes, fluxos
from app.servicos.ativos import concluir
from app.servicos.avaliacao import Avaliador
from app.servicos.simulacao import exigir_cambio, usa_cotas_inteiras
from app.tipos import agora

_uma_por_vez = Lock()


def _carregar(sessao: Session, ids: list[int]) -> dict[int, Ativo]:
    """Relê do banco e, no Postgres, trava as linhas até o fim da transação."""
    if len(ids) != len(set(ids)):
        raise ErroDominio("O mesmo ativo aparece duas vezes")
    encontrados = {
        a.id: a
        for a in sessao.scalars(
            select(Ativo)
            .where(Ativo.id.in_(ids), Ativo.arquivado_em.is_(None))
            .order_by(Ativo.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    }
    if len(encontrados) != len(ids):
        raise nao_encontrado("Ativo")
    return encontrados


def _comprar(ativo: Ativo, valor: Decimal, preco: Decimal | None, cambio: Decimal, inteiras: bool) -> Compra:
    if (ativo.modo_preco == ModoPreco.MERCADO) != (preco is not None):
        raise ErroDominio(f"{ativo.nome} mudou ou está sem preço. Simule de novo", 409)
    return calcular_compra(valor, preco, cambio if ativo.moeda == Moeda.USD else None, inteiras)


def revisar(sessao: Session, dados: RevisaoEntrada) -> dict:
    """Calcula o que cada valor compra de fato. Nada é gravado."""
    ativos = _carregar(sessao, [i.ativo_id for i in dados.itens])
    avaliador = Avaliador(sessao)
    cambio = dados.cambio or exigir_cambio(avaliador)
    parametros = configuracoes.obter(sessao)
    itens, avisos = [], []
    for item in dados.itens:
        ativo = ativos[item.ativo_id]
        preco = avaliador.preco(ativo)
        compra = _comprar(
            ativo, item.valor_brl, preco and preco.valor, cambio, usa_cotas_inteiras(ativo, parametros)
        )
        if compra.quantidade == 0:
            avisos.append(f"O valor de {ativo.nome} não alcança uma cota e ficou de fora.")
            continue
        itens.append(
            {
                "ativo_id": ativo.id,
                "nome": ativo.nome,
                "ticker": ativo.ticker,
                "moeda": ativo.moeda,
                "valor_informado": centavos(item.valor_brl),
                "preco": preco and preco.valor,
                "valor_brl": centavos(compra.valor_brl),
                "valor_nativo": compra.valor_nativo,
                "quantidade": compra.quantidade,
            }
        )
    return {
        "cambio": cambio,
        "total_brl": sum((i["valor_brl"] for i in itens), Decimal("0.00")),
        "itens": itens,
        "avisos": avisos,
    }


def _resumo(dados: AporteNovo) -> str:
    """Identifica o conteúdo, para uma chave repetida não esconder um aporte diferente."""
    conteudo = {
        "cambio": f"{dados.cambio.normalize():f}",
        "itens": sorted(
            [i.ativo_id, f"{i.valor_brl.normalize():f}", None if i.preco is None else f"{i.preco.normalize():f}"]
            for i in dados.itens
        ),
    }
    return hashlib.sha256(json.dumps(conteudo).encode()).hexdigest()


def confirmar(sessao: Session, dados: AporteNovo) -> Aporte:
    """Grava tudo em uma transação. Repetir o pedido devolve o aporte já gravado."""
    resumo = _resumo(dados)
    with _uma_por_vez:
        repetido = sessao.scalar(select(Aporte).where(Aporte.chave_idempotencia == dados.chave))
        if repetido:
            if repetido.hash_conteudo != resumo:
                raise ErroDominio("Este aporte já foi registrado com outros valores. Simule de novo", 409)
            return repetido

        # A inserção vem primeiro: no SQLite ela trava o banco, e o que for lido depois é atual.
        aporte = Aporte(
            chave_idempotencia=dados.chave, hash_conteudo=resumo, data=agora(),
            valor_total_brl=Decimal(0), cambio_usado=dados.cambio,
        )
        sessao.add(aporte)
        sessao.flush()
        ativos = _carregar(sessao, [i.ativo_id for i in dados.itens])
        # Posições antigas ainda sem fluxo precisam entrar antes, ou virariam rendimento.
        fluxos.registrar_pendentes(sessao)
        cambio_mercado = exigir_cambio(Avaliador(sessao))
        parametros = configuracoes.obter(sessao)
        for item in dados.itens:
            ativo = ativos[item.ativo_id]
            compra = _comprar(ativo, item.valor_brl, item.preco, dados.cambio, usa_cotas_inteiras(ativo, parametros))
            if compra.quantidade == 0:
                raise ErroDominio(f"O valor de {ativo.nome} não alcança uma cota. Revise de novo", 409)
            _aplicar(sessao, aporte, ativo, item, compra, cambio_mercado)
        aporte.valor_total_brl = sum(i.valor_brl for i in aporte.itens)
        concluir(sessao)
        return aporte


def _aplicar(
    sessao: Session, aporte: Aporte, ativo: Ativo, item: ItemNovo, compra: Compra, cambio_mercado: Decimal
) -> None:
    aporte.itens.append(
        AporteItem(
            ativo=ativo, valor_brl=compra.valor_brl, valor_nativo=compra.valor_nativo, preco_usado=item.preco,
            quantidade=compra.quantidade, score=item.score, motivo=item.motivo,
        )
    )
    if ativo.modo_preco == ModoPreco.MERCADO:
        ativo.quantidade += compra.quantidade
    else:
        ativo.valor_atual_manual += compra.valor_nativo
        # A data igual à do aporte é o que liga os dois na hora de desfazer.
        sessao.add(
            ValorManual(
                ativo_id=ativo.id, data=aporte.data, valor=ativo.valor_atual_manual, origem=OrigemValor.APORTE
            )
        )
    ativo.ativo_em_watchlist = False
    ativo.atualizado_em = agora()
    # Grava o que foi pago, não posição × preço: spread e arredondamento são custo.
    usd = compra.valor_nativo if ativo.moeda == Moeda.USD else centavos(compra.valor_brl / cambio_mercado)
    sessao.add(
        Fluxo(
            ativo_id=ativo.id, aporte_id=aporte.id, tipo=TipoFluxo.APORTE,
            valor_brl=compra.valor_brl, valor_usd=usd,
        )
    )


def _ultimo_confirmado(sessao: Session) -> int | None:
    return sessao.scalar(
        select(Aporte.id).where(Aporte.status == StatusAporte.CONFIRMADO).order_by(Aporte.id.desc()).limit(1)
    )


def listar(sessao: Session) -> list[dict]:
    ultimo = _ultimo_confirmado(sessao)
    consulta = (
        select(Aporte)
        .order_by(Aporte.id.desc())
        .options(selectinload(Aporte.itens).selectinload(AporteItem.ativo))
    )
    return [descrever(a, a.id == ultimo) for a in sessao.scalars(consulta)]


def descrever(aporte: Aporte, pode_desfazer: bool) -> dict:
    return {
        "id": aporte.id,
        "data": aporte.data,
        "valor_total_brl": aporte.valor_total_brl,
        "cambio_usado": aporte.cambio_usado,
        "status": aporte.status,
        "pode_desfazer": pode_desfazer,
        "itens": [
            {
                "ativo_id": i.ativo_id, "nome": i.ativo.nome, "ticker": i.ativo.ticker, "moeda": i.ativo.moeda,
                "valor_brl": i.valor_brl, "valor_nativo": i.valor_nativo, "preco": i.preco_usado,
                "quantidade": i.quantidade, "motivo": i.motivo,
            }
            for i in aporte.itens
        ],
    }


def desfazer(sessao: Session, aporte_id: int) -> Aporte:
    """Só o último. Recebe o id para um clique duplo não desfazer dois."""
    with _uma_por_vez:
        aporte = sessao.get(Aporte, aporte_id, with_for_update=True)
        if aporte is None:
            raise nao_encontrado("Aporte")
        if aporte.status == StatusAporte.DESFEITO:
            return aporte
        if aporte_id != _ultimo_confirmado(sessao):
            raise ErroDominio("Só o último aporte pode ser desfeito", 409)
        aporte.status = StatusAporte.DESFEITO
        sessao.flush()
        for item in aporte.itens:
            _reverter(sessao, aporte, item)
        # O fluxo contrário usa os valores originais: o efeito no rendimento volta a zero.
        for fluxo in list(sessao.scalars(select(Fluxo).where(Fluxo.aporte_id == aporte_id))):
            sessao.add(
                Fluxo(
                    ativo_id=fluxo.ativo_id, aporte_id=aporte_id, tipo=TipoFluxo.AJUSTE,
                    valor_brl=-fluxo.valor_brl, valor_usd=-fluxo.valor_usd,
                )
            )
        concluir(sessao)
        return aporte


def _reverter(sessao: Session, aporte: Aporte, item: AporteItem) -> None:
    ativo = item.ativo
    sessao.refresh(ativo, with_for_update=True)
    if ativo.arquivado_em is not None:
        raise ErroDominio(f"{ativo.nome} foi removido depois do aporte, então ele não pode ser desfeito", 409)
    if ativo.modo_preco == ModoPreco.MERCADO:
        if ativo.quantidade < item.quantidade:
            raise ErroDominio(
                f"A quantidade de {ativo.nome} diminuiu depois do aporte, então ele não pode ser desfeito", 409
            )
        ativo.quantidade -= item.quantidade
        restante = ativo.quantidade
    else:
        valores = list(
            sessao.scalars(
                select(ValorManual)
                .where(ValorManual.ativo_id == ativo.id)
                .order_by(ValorManual.data.desc(), ValorManual.id.desc())
                .limit(2)
            )
        )
        if len(valores) < 2 or valores[0].data != aporte.data:
            raise ErroDominio(
                f"O valor de {ativo.nome} foi atualizado depois do aporte. "
                "Desfaça essa atualização antes, na Carteira",
                409,
            )
        sessao.delete(valores[0])
        ativo.valor_atual_manual = restante = valores[1].valor
    ativo.atualizado_em = agora()
    if not restante:
        ativo.ativo_em_watchlist = True
