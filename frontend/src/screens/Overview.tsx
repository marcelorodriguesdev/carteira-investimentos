import Decimal from 'decimal.js'
import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { type Category, useCategories } from '../api/categories'
import { type OverviewData, type Mover, useOverview } from '../api/overview'
import { Card } from '../components/Card'
import { PortfolioVsTargets } from '../components/PortfolioVsTargets'
import { QueryState } from '../components/QueryState'
import { HistoryChart } from '../components/HistoryChart'
import { Dot } from '../components/Dot'
import { Returns } from '../components/Returns'
import { PortfolioSummary } from '../components/PortfolioSummary'
import { Screen } from '../components/Screen'
import { describeDeviation, formatPercent, signedPercent } from '../lib/format'
import { showValue, useCurrency } from '../lib/currency'

export function Overview() {
  const overview = useOverview()
  const categories = useCategories()

  return (
    <Screen title="Visão Geral" withCurrency wide>
      {!overview.data || !categories.data ? (
        <Card>
          <QueryState
            error={overview.error ?? categories.error}
            retry={() => {
              overview.refetch()
              categories.refetch()
            }}
          />
        </Card>
      ) : overview.data.asset_count === 0 ? (
        <FirstSteps />
      ) : (
        <Dashboard data={overview.data} categories={categories.data} />
      )}
    </Screen>
  )
}

function Dashboard({ data, categories }: { data: OverviewData; categories: Category[] }) {
  return (
    // Two columns on the Mac; on narrow screens, a single one, in the same reading order.
    <div className="grid gap-4 xl:grid-cols-2 xl:items-start">
      <div className="grid gap-4">
      <PortfolioSummary title="Patrimônio" portfolio={data}>
        <Returns changes={data.changes} />
      </PortfolioSummary>
      <NextContribution data={data} categories={categories} />
      <HistoryChart history={data.history} />
      </div>
      <div className="grid gap-4">
      <PortfolioVsTargets data={data} categories={categories} />
      {(data.gainers.length > 0 || data.losers.length > 0) && (
        <Card title="Maiores altas e baixas">
          <p className="-mt-2 mb-2 text-caption text-secondary">No último pregão de cada ativo</p>
          <ul className="divide-y divide-separator">
            {[...data.gainers, ...data.losers.toReversed()].map((m) => (
              <MoverRow key={m.asset_id} mover={m} />
            ))}
          </ul>
        </Card>
      )}
      {data.tags.length > 0 && <ByTag data={data} />}
      </div>
    </div>
  )
}

function MoverRow({ mover }: { mover: Mover }) {
  const rose = new Decimal(mover.percent).gt(0)
  return (
    <li className="flex min-h-14 items-center justify-between gap-3">
      <span className="min-w-0">
        <span className="block truncate">{mover.name}</span>
        <span className="block text-caption text-secondary">{mover.ticker}</span>
      </span>
      <span className={`shrink-0 font-medium tabular-nums ${rose ? 'text-success' : 'text-danger'}`}>
        <span aria-hidden>{rose ? '▲' : '▼'}</span> {signedPercent(mover.percent)}
      </span>
    </li>
  )
}

function ByTag({ data }: { data: OverviewData }) {
  const { currency } = useCurrency()
  return (
    <Card title="Onde está aplicado">
      <ul className="divide-y divide-separator">
        {data.tags.map(({ tag, total, percent }) => (
          <li key={tag?.id ?? 0} className="flex min-h-14 items-center gap-3">
            <Dot color={tag?.color ?? 'gray'} />
            <span className="min-w-0 flex-1 break-words">{tag?.name ?? 'Sem tag'}</span>
            <span className="text-right tabular-nums">
              {showValue(total, currency)}
              <span className="block text-caption text-secondary">{formatPercent(percent ?? '0', 1)}</span>
            </span>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-caption text-secondary">Um ativo com mais de uma tag é dividido por igual entre elas.</p>
    </Card>
  )
}

function NextContribution({ data, categories }: { data: OverviewData; categories: Category[] }) {
  const below = data.categories
    .filter((c) => c.deviation !== null && new Decimal(c.deviation).lte('-0.05'))
    .sort((a, b) => new Decimal(a.deviation!).cmp(b.deviation!))[0]
  const category = categories.find((c) => c.id === below?.category_id)
  return (
    <Card title="Próximo aporte">
      {below && category ? (
        <p className="flex items-baseline gap-2.5">
          <Dot color={category.color} />
          <span>
            <strong className="font-semibold">{category.name}</strong> é a categoria mais distante da meta:{' '}
            {describeDeviation(below.deviation!)}.
          </span>
        </p>
      ) : (
        <p>Sua carteira está na meta.</p>
      )}
      <Shortcut to="/contribution">Simular aporte</Shortcut>
    </Card>
  )
}

function Shortcut({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link to={to} className="mt-2 inline-flex min-h-11 items-center font-medium text-accent">
      {children}
      <span aria-hidden className="ml-1">
        ›
      </span>
    </Link>
  )
}

function FirstSteps() {
  return (
    <Card title="Vamos começar">
      <ol className="divide-y divide-separator">
        <li className="py-3">
          <strong className="font-semibold">1. Defina suas metas</strong>
          <p className="text-secondary">Quanto da carteira você quer em cada categoria.</p>
          <Shortcut to="/targets">Abrir Metas</Shortcut>
        </li>
        <li className="py-3">
          <strong className="font-semibold">2. Cadastre o primeiro ativo</strong>
          <p className="text-secondary">A partir daí, o app registra seu patrimônio todos os dias.</p>
          <Shortcut to="/portfolio">Abrir Carteira</Shortcut>
        </li>
      </ol>
    </Card>
  )
}
