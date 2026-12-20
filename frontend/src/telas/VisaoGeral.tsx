import Decimal from 'decimal.js'
import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { type Categoria, useCategorias } from '../api/categorias'
import { type DadosVisaoGeral, type Movimento, useVisaoGeral } from '../api/visaoGeral'
import { Card } from '../componentes/Card'
import { CarteiraEMetas } from '../componentes/CarteiraEMetas'
import { Estado } from '../componentes/Estado'
import { GraficoEvolucao } from '../componentes/GraficoEvolucao'
import { Ponto } from '../componentes/Ponto'
import { Rendimentos } from '../componentes/Rendimentos'
import { ResumoCarteira } from '../componentes/ResumoCarteira'
import { Tela } from '../componentes/Tela'
import { descreverDesvio, formatarPercentual, percentualComSinal } from '../lib/formato'
import { mostrarValor, useMoeda } from '../lib/moeda'

export function VisaoGeral() {
  const visao = useVisaoGeral()
  const categorias = useCategorias()

  return (
    <Tela titulo="Visão Geral" comMoeda larga>
      {!visao.data || !categorias.data ? (
        <Card>
          <Estado
            erro={visao.error ?? categorias.error}
            tentar={() => {
              visao.refetch()
              categorias.refetch()
            }}
          />
        </Card>
      ) : visao.data.total_ativos === 0 ? (
        <PrimeirosPassos />
      ) : (
        <Painel dados={visao.data} categorias={categorias.data} />
      )}
    </Tela>
  )
}

function Painel({ dados, categorias }: { dados: DadosVisaoGeral; categorias: Categoria[] }) {
  return (
    // Duas colunas no Mac; no celular, uma só, na mesma ordem de leitura.
    <div className="grid gap-4 xl:grid-cols-2 xl:items-start">
      <div className="grid gap-4">
      <ResumoCarteira titulo="Patrimônio" carteira={dados}>
        <Rendimentos variacoes={dados.variacoes} />
      </ResumoCarteira>
      <ProximoAporte dados={dados} categorias={categorias} />
      <GraficoEvolucao evolucao={dados.evolucao} />
      </div>
      <div className="grid gap-4">
      <CarteiraEMetas dados={dados} categorias={categorias} />
      {(dados.altas.length > 0 || dados.baixas.length > 0) && (
        <Card titulo="Maiores altas e baixas">
          <p className="-mt-2 mb-2 text-nota text-secundario">No último pregão de cada ativo</p>
          <ul className="divide-y divide-divisor">
            {[...dados.altas, ...dados.baixas.toReversed()].map((m) => (
              <LinhaMovimento key={m.ativo_id} movimento={m} />
            ))}
          </ul>
        </Card>
      )}
      {dados.tags.length > 0 && <PorTag dados={dados} />}
      </div>
    </div>
  )
}

function LinhaMovimento({ movimento }: { movimento: Movimento }) {
  const subiu = new Decimal(movimento.percentual).gt(0)
  return (
    <li className="flex min-h-14 items-center justify-between gap-3">
      <span className="min-w-0">
        <span className="block truncate">{movimento.nome}</span>
        <span className="block text-nota text-secundario">{movimento.ticker}</span>
      </span>
      <span className={`shrink-0 font-medium tabular-nums ${subiu ? 'text-sucesso' : 'text-erro'}`}>
        <span aria-hidden>{subiu ? '▲' : '▼'}</span> {percentualComSinal(movimento.percentual)}
      </span>
    </li>
  )
}

function PorTag({ dados }: { dados: DadosVisaoGeral }) {
  const { moeda } = useMoeda()
  return (
    <Card titulo="Onde está aplicado">
      <ul className="divide-y divide-divisor">
        {dados.tags.map(({ tag, total, percentual }) => (
          <li key={tag?.id ?? 0} className="flex min-h-14 items-center gap-3">
            <Ponto cor={tag?.cor ?? 'cinza'} />
            <span className="min-w-0 flex-1 break-words">{tag?.nome ?? 'Sem tag'}</span>
            <span className="text-right tabular-nums">
              {mostrarValor(total, moeda)}
              <span className="block text-nota text-secundario">{formatarPercentual(percentual ?? '0', 1)}</span>
            </span>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-nota text-secundario">Um ativo com mais de uma tag é dividido por igual entre elas.</p>
    </Card>
  )
}

function ProximoAporte({ dados, categorias }: { dados: DadosVisaoGeral; categorias: Categoria[] }) {
  const abaixo = dados.categorias
    .filter((c) => c.desvio !== null && new Decimal(c.desvio).lte('-0.05'))
    .sort((a, b) => new Decimal(a.desvio!).cmp(b.desvio!))[0]
  const categoria = categorias.find((c) => c.id === abaixo?.categoria_id)
  return (
    <Card titulo="Próximo aporte">
      {abaixo && categoria ? (
        <p className="flex items-baseline gap-2.5">
          <Ponto cor={categoria.cor} />
          <span>
            <strong className="font-semibold">{categoria.nome}</strong> é a categoria mais distante da meta:{' '}
            {descreverDesvio(abaixo.desvio!)}.
          </span>
        </p>
      ) : (
        <p>Sua carteira está na meta.</p>
      )}
      <Atalho para="/aporte">Simular aporte</Atalho>
    </Card>
  )
}

function Atalho({ para, children }: { para: string; children: ReactNode }) {
  return (
    <Link to={para} className="mt-2 inline-flex min-h-11 items-center font-medium text-destaque">
      {children}
      <span aria-hidden className="ml-1">
        ›
      </span>
    </Link>
  )
}

function PrimeirosPassos() {
  return (
    <Card titulo="Vamos começar">
      <ol className="divide-y divide-divisor">
        <li className="py-3">
          <strong className="font-semibold">1. Defina suas metas</strong>
          <p className="text-secundario">Quanto da carteira você quer em cada categoria.</p>
          <Atalho para="/metas">Abrir Metas</Atalho>
        </li>
        <li className="py-3">
          <strong className="font-semibold">2. Cadastre o primeiro ativo</strong>
          <p className="text-secundario">A partir daí, o app registra seu patrimônio todos os dias.</p>
          <Atalho para="/carteira">Abrir Carteira</Atalho>
        </li>
      </ol>
    </Card>
  )
}
