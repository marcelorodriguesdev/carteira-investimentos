import type { Category } from '../api/categories'
import type { OverviewData } from '../api/overview'
import { colorCss } from '../lib/colors'
import { describeDeviation, formatPercent } from '../lib/format'
import { showValue, useCurrency } from '../lib/currency'
import { Card } from './Card'
import { Dot } from './Dot'
import { Donut } from './Donut'

/** Donut with today's portfolio and, below, each category against its own target. */
export function PortfolioVsTargets({ data, categories }: { data: OverviewData; categories: Category[] }) {
  const { currency } = useCurrency()
  const rows = data.categories.flatMap((d) => {
    const category = categories.find((c) => c.id === d.category_id)
    return category ? [{ ...d, category }] : []
  })

  return (
    <Card title="Carteira e metas">
      <Donut
        slices={rows.map(({ category, percent }) => ({
          name: category.name,
          value: Number(percent ?? 0),
          color: colorCss(category.color),
          label: formatPercent(percent ?? '0', 1),
        }))}
      >
        <span className="text-caption text-secondary">Carteira atual</span>
        <span className="text-title tabular-nums">{showValue(data.total, currency)}</span>
      </Donut>
      <ul className="mt-6 grid gap-5">
        {rows.map(({ category, percent, target, deviation, total }) => (
          <li key={category.id}>
            <div className="flex items-baseline gap-2.5">
              <Dot color={category.color} />
              <span className="flex-1 font-medium">{category.name}</span>
              <span className="font-medium tabular-nums">{formatPercent(percent ?? '0', 1)}</span>
            </div>
            <div aria-hidden className="relative my-2 h-2 rounded-full bg-fill">
              <div
                className="h-full rounded-full"
                style={{ width: `${Math.min(100, Number(percent ?? 0))}%`, background: colorCss(category.color) }}
              />
              <div
                className="absolute -inset-y-1 w-0.5 -translate-x-1/2 rounded-full bg-foreground"
                style={{ left: `clamp(1px, ${Number(target)}%, calc(100% - 1px))` }}
              />
            </div>
            <div className="flex justify-between gap-3 text-caption text-secondary tabular-nums">
              <span>
                Meta {formatPercent(target)}
                {deviation !== null && ` · ${describeDeviation(deviation).replace(' da meta', '')}`}
              </span>
              <span>{showValue(total, currency)}</span>
            </div>
          </li>
        ))}
      </ul>
      <p className="mt-4 text-caption text-secondary">O traço em cada barra marca a meta.</p>
    </Card>
  )
}
