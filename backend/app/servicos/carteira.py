from datetime import timedelta

from sqlalchemy.orm import Session

from app.dominio.moeda import percentual, somar
from app.servicos import ativos, categorias
from app.servicos.avaliacao import Avaliador
from app.tipos import agora

# Acima da validade do cache: só acusa atraso quando a atualização falhou de fato.
ATRASO = timedelta(minutes=30)


def resumir_cambio(avaliador: Avaliador) -> dict | None:
    cambio = avaliador.cotacao_cambio
    return cambio and {
        "valor": cambio.preco,
        "atualizado_em": cambio.atualizado_em,
        "atrasado": cambio.atualizado_em < agora() - ATRASO,
    }


def montar(sessao: Session) -> dict:
    """Visão completa da carteira. Só lê o banco: a tela nunca espera o Yahoo."""
    avaliador = Avaliador(sessao)
    lista = ativos.listar(sessao)
    valores = {a.id: avaliador.valor(a) for a in lista}
    conhecidos = [a for a in lista if valores[a.id] is not None]
    total = somar(valores[a.id] for a in conhecidos)
    limite = agora() - ATRASO

    por_categoria = []
    totais = {}
    for categoria in categorias.listar(sessao):
        totais[categoria.id] = somar(valores[a.id] for a in conhecidos if a.categoria_id == categoria.id)
        por_categoria.append(
            {
                "categoria_id": categoria.id,
                "total": totais[categoria.id],
                "percentual": percentual(totais[categoria.id], total),
            }
        )

    linhas = []
    usadas = []
    for ativo in lista:
        preco = avaliador.preco(ativo)
        valor = valores[ativo.id]
        if preco and preco.atualizado_em:
            usadas.append(preco.atualizado_em)
        linhas.append(
            {
                "ativo": ativo,
                "preco": preco
                and {
                    "valor": preco.valor,
                    "origem": preco.origem,
                    "atualizado_em": preco.atualizado_em,
                    "atrasado": preco.atualizado_em is not None and preco.atualizado_em < limite,
                },
                "valor": valor,
                "variacao_pregao": avaliador.variacao_pregao(ativo),
                "percentual_categoria": valor and percentual(valor, totais[ativo.categoria_id]),
                "percentual_carteira": valor and percentual(valor, total),
            }
        )

    cambio = avaliador.cotacao_cambio
    if cambio:
        usadas.append(cambio.atualizado_em)
    return {
        "total": total,
        "cambio": resumir_cambio(avaliador),
        "cotacoes_em": max(usadas, default=None),
        "sem_preco": len(lista) - len(conhecidos),
        "categorias": por_categoria,
        "linhas": linhas,
    }
