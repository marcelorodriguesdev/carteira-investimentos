import type { ReactNode } from 'react'
import type { PortfolioData } from '../api/portfolio'
import { useQuotes } from '../api/portfolio'
import { formatMoney } from '../lib/format'
import { showValue, other, useCurrency } from '../lib/currency'
import { timeAgo, useNow } from '../lib/time'
import { Card } from './Card'

const assetList = new Intl.ListFormat('pt-BR')

interface Props {
  title?: string
  portfolio: Pick<PortfolioData, 'total' | 'fx_rate' | 'quotes_at' | 'missing_price'>
  children?: ReactNode
}

/** Total, FX rate and quote status. */
export function PortfolioSummary({ title = 'Total', portfolio, children }: Props) {
  const { currency } = useCurrency()
  const now = useNow()
  const { failures, error, refreshing, refresh } = useQuotes()

  const missing = failures.filter((f) => f.reason === 'not_found').map((f) => f.ticker)
  const noAnswer = failures.some((f) => f.reason === 'unavailable')
  const warnings = [
    error?.message,
    noAnswer &&
      (portfolio.quotes_at
        ? 'O Yahoo não respondeu a tudo. Estou usando os últimos preços salvos.'
        : 'O Yahoo não respondeu. Tente atualizar em instantes.'),
    missing.length > 0 && `O Yahoo não tem preço para ${assetList.format(missing)}. Confira o ticker ou informe um preço manual.`,
    portfolio.missing_price > 0 &&
      !refreshing &&
      (portfolio.missing_price === 1
        ? '1 ativo está sem preço e ficou fora do total.'
        : `${portfolio.missing_price} ativos estão sem preço e ficaram fora do total.`),
  ].filter(Boolean)

  return (
    <Card>
      <p className="text-caption text-secondary">{title}</p>
      <p className="text-large-title tabular-nums">{showValue(portfolio.total, currency)}</p>
      <p className="text-secondary tabular-nums">{showValue(portfolio.total, other(currency))}</p>

      {children}

      <div className="mt-3 flex items-center justify-between gap-3 border-t border-separator pt-2">
        <p className="text-caption text-secondary">
          {portfolio.fx_rate && (
            <span className="block tabular-nums">Dólar a {formatMoney(portfolio.fx_rate.value, 'BRL')}</span>
          )}
          {portfolio.quotes_at
            ? `Atualizado ${timeAgo(portfolio.quotes_at, now)}`
            : refreshing
              ? 'Buscando cotações…'
              : 'Sem cotações ainda'}
        </p>
        <button
          type="button"
          disabled={refreshing}
          onClick={refresh}
          className="flex min-h-11 shrink-0 items-center gap-2 font-medium text-accent disabled:text-secondary"
        >
          {refreshing && (
            <span
              aria-hidden
              className="size-4 animate-spin rounded-full border-2 border-current border-r-transparent"
            />
          )}
          {refreshing ? 'Atualizando…' : 'Atualizar agora'}
        </button>
      </div>

      <div role="status">
        {warnings.map((warning) => (
          <p key={String(warning)} className="mt-2 rounded-xl bg-fill px-3 py-2 text-caption">
            {warning}
          </p>
        ))}
      </div>
    </Card>
  )
}
