"""Junta a carteira salva ao motor de aporte. Só lê o banco."""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.dominio.alocacao import (
    SaldoCategoria,
    alocar_categorias,
    calcular_compra,
    comprar_cotas,
    distribuir_com_minimo,
)
from app.dominio.moeda import CENTAVO, centavos
from app.dominio.parametros import Parametros
from app.dominio.score import Candidato, alvos_por_nota, numero, pontuar
from app.erros import ErroDominio
from app.modelos import Ativo
from app.modelos.enums import ModoPreco, Moeda
from app.servicos import ativos, carteira, categorias, configuracoes, fundamentos
from app.servicos.avaliacao import Avaliador

ZERO = Decimal("0.00")


def usa_cotas_inteiras(ativo: Ativo, parametros: Parametros) -> bool:
    return parametros.cotas_inteiras_b3 and (ativo.ticker or "").endswith(".SA")


def exigir_cambio(avaliador: Avaliador) -> Decimal:
    if not avaliador.cambio:
        raise ErroDominio("Ainda não há cotação do dólar. Atualize as cotações e tente de novo", 503)
    return avaliador.cambio


def _nomes(lista: list[Ativo]) -> str:
    nomes = [a.nome for a in lista]
    return nomes[0] if len(nomes) == 1 else f"{', '.join(nomes[:-1])} e {nomes[-1]}"


def simular(sessao: Session, aporte: Decimal) -> dict:
    aporte = centavos(aporte)
    avaliador = Avaliador(sessao)
    cambio = exigir_cambio(avaliador)
    parametros = configuracoes.obter(sessao)
    empresas = fundamentos.listar(sessao)
    avisos = []

    lista = ativos.listar(sessao)
    precos = {a.id: avaliador.preco(a) for a in lista}
    valores = {a.id: avaliador.valor(a) for a in lista}
    sem_preco = [a for a in lista if a.modo_preco == ModoPreco.MERCADO and precos[a.id] is None]
    if sem_preco:
        avisos.append(f"Sem preço e fora das contas: {_nomes(sem_preco)}.")
    disponiveis = [a for a in lista if a not in sem_preco]
    sugeriveis = [a for a in disponiveis if a.nota != 0]

    todas = categorias.listar(sessao)
    saldos = [
        SaldoCategoria(
            c.id,
            c.meta_percentual,
            sum((valores[a.id].brl for a in disponiveis if a.categoria_id == c.id), ZERO),
            any(a.categoria_id == c.id for a in sugeriveis),
        )
        for c in todas
    ]
    total = sum((s.valor for s in saldos), ZERO)
    alocacoes = alocar_categorias(saldos, aporte)

    itens, resumo = [], []
    for categoria, saldo, alocacao in zip(todas, saldos, alocacoes, strict=True):
        if alocacao.deficit and not saldo.elegivel:
            avisos.append(
                f"{categoria.nome} está abaixo da meta, mas não tem ativo que possa receber. "
                "A parte dela foi para as outras categorias."
            )
        grupo = [a for a in sugeriveis if a.categoria_id == categoria.id]
        alvos = alvos_por_nota(alocacao.alvo, [a.nota for a in grupo])
        scores = [
            pontuar(
                Candidato(
                    tipo=a.subtipo.value,
                    preco=precos[a.id] and precos[a.id].valor,
                    nota=a.nota,
                    valor_atual=valores[a.id].brl,
                    valor_alvo=alvo,
                    fundamentos=empresas.get(a.ticker),
                ),
                parametros,
            )
            for a, alvo in zip(grupo, alvos, strict=True)
        ]
        sugeridos = distribuir_com_minimo(
            alocacao.valor, [s.pontos for s in scores], parametros.concentracao_maxima, parametros.minimo_por_ativo
        )
        if grupo and all(usa_cotas_inteiras(a, parametros) for a in grupo):
            cotacoes = [precos[a.id].valor for a in grupo]
            cotas, _ = comprar_cotas(sugeridos, cotacoes, parametros.concentracao_maxima)
            # Arredonda para cima: o valor precisa comprar de novo a mesma quantidade de cotas.
            sugeridos = [(n * p).quantize(CENTAVO, rounding="ROUND_CEILING") for n, p in zip(cotas, cotacoes, strict=True)]

        atual = saldo.valor * 100 / total if total else ZERO
        distancia = categoria.meta_percentual - atual
        contexto = f"{categoria.nome} {numero(distancia)} p.p. abaixo da meta" if distancia >= Decimal("0.1") else None
        for ativo, score, sugerido in zip(grupo, scores, sugeridos, strict=True):
            itens.append(_item(ativo, avaliador, parametros, cambio, sugerido, score, contexto))
        resumo.append(
            {
                "categoria_id": categoria.id,
                "meta": categoria.meta_percentual,
                "percentual_atual": centavos(atual),
                "percentual_depois": centavos((saldo.valor + sum(sugeridos, ZERO)) * 100 / (total + aporte)),
                "valor": centavos(sum(sugeridos, ZERO)),
            }
        )

    for ativo in disponiveis:
        if ativo.nota == 0:
            itens.append(_item(ativo, avaliador, parametros, cambio, ZERO, None, None))
    alocado = sum((i["valor_brl"] for i in itens), ZERO)
    if not sugeriveis:
        avisos.append("Nenhum ativo pode receber aporte. Cadastre um ativo ou revise as notas 0.")
    elif not alocado and aporte:
        avisos.append("O valor não alcança uma cota dos ativos sugeridos.")
    return {
        "valor_brl": aporte,
        "cambio": carteira.resumir_cambio(avaliador),
        "nao_alocado": aporte - alocado,
        "categorias": resumo,
        "itens": sorted(itens, key=lambda i: (-i["valor_brl"], -(i["score"] or 0), i["nome"].casefold())),
        "avisos": avisos,
    }


def _item(ativo, avaliador, parametros, cambio, valor, score, contexto) -> dict:
    preco = avaliador.preco(ativo)
    inteiras = usa_cotas_inteiras(ativo, parametros)
    compra = calcular_compra(
        valor, preco and preco.valor, cambio if ativo.moeda == Moeda.USD else None, inteiras
    )
    partes = [contexto, *score.destaques] if score else ["Nota 0, fora das sugestões"]
    texto = "; ".join(p for p in partes if p)
    return {
        "ativo_id": ativo.id,
        "nome": ativo.nome,
        "ticker": ativo.ticker,
        "categoria_id": ativo.categoria_id,
        "moeda": ativo.moeda,
        "preco": preco and preco.valor,
        "cotas_inteiras": inteiras,
        "valor_brl": centavos(valor),
        "valor_nativo": compra.valor_nativo,
        "quantidade": compra.quantidade,
        "motivo": texto[:1].upper() + texto[1:],
        "score": score and score.pontos,
        "componentes": score.componentes if score else [],
        "sem_fundamentos": bool(score and score.sem_fundamentos),
        "dados_incompletos": bool(score and score.dados_incompletos),
    }
