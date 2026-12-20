import Decimal from 'decimal.js'
import type { OverviewData, Change } from '../api/overview'
import { shortDay, longDay, parseDay } from '../lib/dates'
import { signedMoney, type Currency, signedPercent } from '../lib/format'
import { useCurrency } from '../lib/currency'

const inCurrency = (value: { brl: string | null; usd: string | null }, currency: Currency) => (currency === 'BRL' ? value.brl : value.usd)

function yesterday() {
  const data = new Date()
  data.setDate(data.getDate() - 1)
  return longDay(data)
}

/** "Hoje" only when the comparison really is with yesterday; otherwise, says since when. */
function dayLabel({ since }: Change) {
  if (!since) return 'Hoje'
  const data = parseDay(since)
  const label = longDay(data)
  return label === yesterday() || label === longDay(new Date()) ? 'Hoje' : `Desde ${shortDay(data)}`
}

export function Returns({ changes }: { changes: OverviewData['changes'] }) {
  const { currency } = useCurrency()
  const start = changes.start.since
  const rows: [string, Change, string?][] = [
    [dayLabel(changes.day), changes.day],
    ['Neste mês', changes.month],
    ['Desde o início', changes.start, start ? `${longDay(parseDay(start))}` : undefined],
  ]
  return (
    <div className="mt-4 border-t border-separator pt-3">
      <h2 className="font-semibold">Rendimento</h2>
      <p className="text-caption text-secondary">Sem contar o dinheiro que entrou ou saiu</p>
      <ul className="mt-1 divide-y divide-separator">
        {rows.map(([label, change, rating]) => {
          const gain = inCurrency(change.gain, currency)
          const percent = inCurrency(change.percent, currency)
          const growth = inCurrency(change.growth, currency)
          const sign = gain === null ? 0 : new Decimal(gain).cmp(0)
          return (
            <li key={label} className="grid grid-cols-[1fr_auto] gap-x-3 py-2.5">
              <span>{label}</span>
              <span
                className={`text-right font-medium tabular-nums ${sign > 0 ? 'text-success' : sign < 0 ? 'text-danger' : ''}`}
              >
                {gain === null ? '—' : signedMoney(gain, currency)}
              </span>
              <span className="text-caption text-secondary tabular-nums">
                {rating && <span className="block">{rating}</span>}
                {growth !== null &&
                  growth !== gain &&
                  `Com entradas e saídas: ${signedMoney(growth, currency)}`}
              </span>
              <span className="text-right text-caption text-secondary tabular-nums">
                {percent !== null && signedPercent(percent)}
              </span>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
