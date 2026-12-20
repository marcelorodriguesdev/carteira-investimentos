import { useState } from 'react'
import Decimal from 'decimal.js'
import type { ItemSimulado, Simulacao } from '../api/aportes'
import type { Categoria } from '../api/categorias'
import { descreverDiferenca, lerValor, somarValores } from '../lib/aporte'
import { formatarDinheiro, formatarPercentual, formatarQuantidade } from '../lib/formato'
import { Botao } from './Botao'
import { Selecao } from './Campo'
import { Card } from './Card'
import { ExplicacaoScore } from './ExplicacaoScore'
import { Ponto } from './Ponto'
import { RevisaoAporte } from './RevisaoAporte'
import { Sheet } from './Sheet'

interface Props {
  simulacao: Simulacao
  categorias: Categoria[]
  aoRegistrar: () => void
}

/** Sugestões editáveis. Cada simulação monta este componente de novo. */
export function Sugestoes({ simulacao, categorias, aoRegistrar }: Props) {
  const [textos, setTextos] = useState<Record<number, string>>(() =>
    Object.fromEntries(
      simulacao.itens
        .filter((i) => new Decimal(i.valor_brl).gt(0))
        .map((i) => [i.ativo_id, formatarDinheiro(i.valor_brl, 'BRL').replace(/^R\$\s/, '')]),
    ),
  )
  const [explicado, setExplicado] = useState<{ item: ItemSimulado; aberta: boolean } | null>(null)
  const [revisando, setRevisando] = useState(false)

  const naLista = simulacao.itens.filter((i) => i.ativo_id in textos)
  const foraDaLista = simulacao.itens.filter((i) => !(i.ativo_id in textos))
  const soma = somarValores(Object.values(textos))
  const invalido = Object.values(textos).some((t) => lerValor(t) === null)
  const diferenca = descreverDiferenca(soma, simulacao.valor_brl)
  const escolhidos = naLista.flatMap((item) => {
    const valor = lerValor(textos[item.ativo_id]!)
    return valor && new Decimal(valor).gt(0) ? [{ item, valor }] : []
  })

  return (
    <>
      {simulacao.avisos.map((aviso) => (
        <p key={aviso} role="status" className="rounded-2xl bg-preenchimento px-4 py-3 text-nota">
          {aviso}
        </p>
      ))}

      {categorias.map((categoria) => {
        const itens = naLista.filter((i) => i.categoria_id === categoria.id)
        const resumo = simulacao.categorias.find((c) => c.categoria_id === categoria.id)
        if (!itens.length || !resumo) return null
        return (
          <Card
            key={categoria.id}
            titulo={categoria.nome}
            lateral={
              <p className="text-right font-semibold tabular-nums">
                {formatarDinheiro(somarValores(itens.map((i) => textos[i.ativo_id]!)), 'BRL')}
              </p>
            }
          >
            <p className="-mt-2 mb-1 flex items-center gap-2 text-nota text-secundario tabular-nums">
              <Ponto cor={categoria.cor} />
              {formatarPercentual(resumo.percentual_atual, 1)} da carteira hoje, meta {formatarPercentual(resumo.meta)}
            </p>
            <ul className="divide-y divide-divisor">
              {itens.map((item) => (
                <LinhaSugestao
                  key={item.ativo_id}
                  item={item}
                  texto={textos[item.ativo_id]!}
                  aoMudar={(t) => setTextos({ ...textos, [item.ativo_id]: t })}
                  aoExplicar={() => setExplicado({ item, aberta: true })}
                />
              ))}
            </ul>
          </Card>
        )
      })}

      <Card>
        {foraDaLista.length > 0 && (
          <div className="mb-4">
            <Selecao
              rotulo="Incluir outro ativo"
              value=""
              onChange={(e) => e.target.value && setTextos({ ...textos, [Number(e.target.value)]: '' })}
            >
              <option value="">Escolher…</option>
              {foraDaLista.map((i) => (
                <option key={i.ativo_id} value={i.ativo_id}>
                  {i.nome}
                </option>
              ))}
            </Selecao>
          </div>
        )}
        <div role="status" className="flex items-baseline justify-between gap-3 tabular-nums">
          <span>
            Soma
            <span className="block text-nota text-secundario">
              de {formatarDinheiro(simulacao.valor_brl, 'BRL')} do aporte
            </span>
          </span>
          <span className="text-right">
            <span className="text-titulo">{formatarDinheiro(soma, 'BRL')}</span>
            {diferenca && <span className="block text-nota font-medium">{diferenca}</span>}
          </span>
        </div>
        <Botao
          className="mt-4 w-full"
          disabled={invalido || escolhidos.length === 0}
          onClick={() => setRevisando(true)}
        >
          Revisar aporte
        </Botao>
      </Card>

      <Sheet
        titulo={explicado?.item.nome ?? ''}
        aberta={explicado?.aberta ?? false}
        aoFechar={() => setExplicado((e) => e && { ...e, aberta: false })}
      >
        {explicado && <ExplicacaoScore item={explicado.item} />}
      </Sheet>
      <RevisaoAporte
        aberta={revisando}
        escolhidos={escolhidos}
        aporte={simulacao.valor_brl}
        cambio={simulacao.cambio.valor}
        aoVoltar={() => setRevisando(false)}
        aoRegistrar={aoRegistrar}
      />
    </>
  )
}

interface PropsLinha {
  item: ItemSimulado
  texto: string
  aoMudar: (texto: string) => void
  aoExplicar: () => void
}

function LinhaSugestao({ item, texto, aoMudar, aoExplicar }: PropsLinha) {
  const valor = lerValor(texto)
  const intacto = valor !== null && new Decimal(valor).eq(item.valor_brl) && !new Decimal(valor).isZero()
  const selo = item.dados_incompletos
    ? 'Dados incompletos'
    : item.sem_fundamentos && item.componentes.some((c) => c.chave === 'em_baixa')
      ? 'Sem fundamentos disponíveis'
      : null
  const compra = [
    item.quantidade !== null && `${formatarQuantidade(item.quantidade)} ${item.cotas_inteiras ? 'cotas' : 'un.'}`,
    item.moeda === 'USD' && formatarDinheiro(item.valor_nativo, 'USD'),
  ].filter(Boolean)
  return (
    <li className="grid grid-cols-[1fr_9rem] gap-x-3 py-3">
      <div className="min-w-0">
        <p className="font-medium break-words">{item.nome}</p>
        {item.ticker && <p className="text-nota text-secundario">{item.ticker}</p>}
      </div>
      <div>
        <div className="relative">
          <span aria-hidden className="absolute inset-y-0 left-3 flex items-center text-secundario">
            R$
          </span>
          <input
            type="text"
            inputMode="decimal"
            autoComplete="off"
            aria-label={`Valor para ${item.nome}, em reais`}
            aria-invalid={valor === null || undefined}
            className="campo pl-10! text-right tabular-nums"
            value={texto}
            onChange={(e) => aoMudar(e.target.value)}
          />
        </div>
        <p className="mt-1 min-h-[1.4em] text-right text-nota text-secundario tabular-nums">
          {valor === null ? <span className="text-erro">Valor inválido</span> : intacto && compra.map((c) => <span key={String(c)} className="block">{c}</span>)}
        </p>
      </div>
      <div className="col-span-2 text-nota text-secundario">
        <p>{item.motivo}</p>
        {selo && <p className="mt-0.5 font-medium text-texto">{selo}</p>}
        {item.score !== null && (
          <button type="button" onClick={aoExplicar} className="min-h-11 font-medium text-destaque">
            Score {new Decimal(item.score).toFixed(0)}: ver como foi calculado
            <span className="sr-only"> para {item.nome}</span>
          </button>
        )}
      </div>
    </li>
  )
}
