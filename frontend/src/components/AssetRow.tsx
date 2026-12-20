import type { Row } from '../api/portfolio'
import { formatPercent, formatPrice, formatQuantity, signedMoney, signedPercent } from '../lib/format'
import { longDay, parseDay } from '../lib/dates'
import { showValue, other } from '../lib/currency'
import { timeAgo } from '../lib/time'
import { TagLabel } from './TagLabel'

/** One asset in the list. The native currency is always highlighted, whatever the picker says. */
export function AssetRow({ row, now, onPress }: { row: Row; now: number; onPress: () => void }) {
  const { asset, price, value, performance } = row
  const hasPosition = asset.pricing_mode === 'manual' ? Number(asset.manual_value) > 0 : Number(asset.quantity) > 0
  const quote = price && formatPrice(price.value, asset.currency)

  const identification = [
    asset.ticker ?? asset.rate_index,
    asset.maturity && `vence ${asset.maturity}`,
    asset.pricing_mode === 'market' &&
      (hasPosition ? `${formatQuantity(asset.quantity)} × ${quote ?? 'sem preço'}` : quote),
  ]
  const weights = [
    hasPosition && row.category_percent && `${formatPercent(row.category_percent, 1)} da categoria`,
    hasPosition && row.portfolio_percent && `${formatPercent(row.portfolio_percent, 1)} da carteira`,
    asset.rating !== null && `nota ${Number(asset.rating)}`,
  ]
  const statusText =
    price?.source === 'manual'
      ? 'Preço manual'
      : price?.updated_at
        ? `${price.stale ? '⚠ Preço antigo, salvo' : 'Atualizado'} ${timeAgo(price.updated_at, now)}`
        : asset.pricing_mode === 'manual'
          ? `Atualizado ${timeAgo(asset.updated_at, now)}`
          : null

  const merge = (parts: unknown[]) => parts.filter(Boolean).join(' · ')
  const primary = !hasPosition
    ? asset.on_watchlist
      ? 'Acompanhando'
      : 'Sem posição'
    : value
      ? showValue(value, asset.currency)
      : 'Sem preço'

  return (
    <button
      type="button"
      onClick={onPress}
      className="grid min-h-16 w-full grid-cols-[1fr_auto] gap-x-3 rounded-xl px-2 py-3 text-left text-caption text-secondary tabular-nums"
    >
      <span className="text-body font-medium break-words text-foreground">{asset.name}</span>
      <span className={`text-right text-body ${hasPosition && value ? 'font-medium text-foreground' : ''}`}>{primary}</span>
      <span>{merge(identification)}</span>
      <span className="text-right">{hasPosition && value && showValue(value, other(asset.currency))}</span>
      {performance && (
        <span className="col-span-2">
          <span className={`font-medium ${Number(performance.gain) < 0 ? 'text-danger' : 'text-success'}`}>
            Rendeu {signedMoney(performance.gain, asset.currency)} ({signedPercent(performance.percent)})
          </span>
          {performance.annual_percent && ` · ${formatPercent(performance.annual_percent, 1)} ao ano`}
          {performance.since && ` · desde ${longDay(parseDay(performance.since))}`}
        </span>
      )}
      {[weights, [statusText]].map(
        (parts, i) =>
          merge(parts) && (
            <span key={i} className="col-span-2">
              {merge(parts)}
            </span>
          ),
      )}
      {asset.tags.length > 0 && (
        <span className="col-span-2 mt-1.5 flex flex-wrap gap-1.5 text-foreground">
          {asset.tags.map((t) => (
            <TagLabel key={t.id} tag={t} />
          ))}
        </span>
      )}
    </button>
  )
}
