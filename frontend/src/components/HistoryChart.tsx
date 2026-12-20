import { useState } from 'react'
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { HistoryPoint } from '../api/overview'
import { shortDay, longDay, filterPeriod, parseDay, type Period } from '../lib/dates'
import { formatMoney } from '../lib/format'
import { useCurrency } from '../lib/currency'
import { Card } from './Card'
import { Segmented } from './Segmented'

const PERIODS: { value: Period; text: string }[] = [
  { value: '1M', text: '1M' },
  { value: '6M', text: '6M' },
  { value: '1A', text: '1A' },
  { value: 'tudo', text: 'Tudo' },
]

const compact = new Intl.NumberFormat('pt-BR', { notation: 'compact', maximumFractionDigits: 1 })

export function HistoryChart({ history }: { history: HistoryPoint[] }) {
  const { currency } = useCurrency()
  const [period, setPeriod] = useState<Period>('1M')
  const points = filterPeriod(history, period).map((p) => {
    const text = currency === 'BRL' ? p.brl : p.usd
    // Number only positions the point; the displayed value comes from the exact text.
    return { when: parseDay(p.data).getTime(), value: Number(text), text }
  })
  const first = points[0]
  const last = points.at(-1)

  return (
    <Card title="Evolução do patrimônio">
      <Segmented label="Período" options={PERIODS} value={period} onChange={setPeriod} />
      {first && last && points.length > 1 ? (
        <>
          <div
            role="img"
            aria-label={`De ${formatMoney(first.text, currency)} em ${longDay(new Date(first.when))} para ${formatMoney(last.text, currency)} em ${longDay(new Date(last.when))}`}
            className="mt-4 h-52"
          >
            <ResponsiveContainer>
              <LineChart data={points} accessibilityLayer={false} margin={{ top: 8, right: 8, bottom: 0, left: 8 }}>
                <XAxis
                  dataKey="when"
                  type="number"
                  scale="time"
                  domain={['dataMin', 'dataMax']}
                  ticks={[first.when, last.when]}
                  tickFormatter={(t: number) => shortDay(new Date(t))}
                  interval="preserveStartEnd"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: 'var(--ui-secondary)', fontSize: 12 }}
                />
                <YAxis
                  orientation="right"
                  width={56}
                  tickCount={3}
                  padding={{ bottom: 10 }}
                  domain={['auto', 'auto']}
                  tickFormatter={(v: number) => compact.format(v)}
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: 'var(--ui-secondary)', fontSize: 12 }}
                />
                <Tooltip
                  isAnimationActive={false}
                  cursor={{ stroke: 'var(--ui-separator)' }}
                  content={({ payload }) => {
                    const point = payload?.[0]?.payload as (typeof points)[number] | undefined
                    return point ? (
                      <div className="rounded-xl bg-elevated px-3 py-2 text-caption text-foreground shadow-lg">
                        <strong className="block">{formatMoney(point.text, currency)}</strong>
                        {longDay(new Date(point.when))}
                      </div>
                    ) : null
                  }}
                />
                <Line
                  dataKey="value"
                  type="monotone"
                  stroke="var(--ui-blue)"
                  strokeWidth={2}
                  strokeLinecap="round"
                  dot={false}
                  activeDot={{ r: 5, stroke: 'var(--ui-card)', strokeWidth: 2 }}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <details className="mt-2">
            <summary className="flex min-h-11 cursor-pointer items-center text-caption font-medium text-accent">
              Ver em tabela
            </summary>
            <div className="max-h-64 overflow-y-auto">
              <table className="w-full text-caption tabular-nums">
                <thead className="sr-only">
                  <tr>
                    <th>Dia</th>
                    <th>Patrimônio</th>
                  </tr>
                </thead>
                <tbody>
                  {points.toReversed().map((p) => (
                    <tr key={p.when} className="border-t border-separator">
                      <td className="py-2">{longDay(new Date(p.when))}</td>
                      <td className="py-2 text-right">{formatMoney(p.text, currency)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      ) : (
        <p className="px-4 py-10 text-center text-secondary">
          {history.length > 1
            ? 'Há menos de dois dias registrados neste período.'
            : 'O app registra seu patrimônio uma vez por dia. A linha aparece a partir do segundo dia.'}
        </p>
      )}
    </Card>
  )
}
