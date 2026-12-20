import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { Currency } from '../lib/format'
import type { Asset } from './assets'
import { api } from './client'

/** null when there is no FX rate to convert. */
export interface Value {
  brl: string | null
  usd: string | null
}

export interface Price {
  value: string
  source: 'yahoo' | 'manual'
  updated_at: string | null
  stale: boolean
}

export interface Row {
  asset: Asset
  price: Price | null
  value: Value | null
  category_percent: string | null
  portfolio_percent: string | null
  /** What a manually valued asset earned, in its own currency. */
  performance: Performance | null
}

export interface Performance {
  invested: string
  gain: string
  percent: string
  since: string | null
  /** Only with a single application held for 30 days or more. */
  annual_percent: string | null
}

export interface PortfolioData {
  total: Value
  fx_rate: { value: string; updated_at: string; stale: boolean } | null
  quotes_at: string | null
  missing_price: number
  categories: { category_id: number; total: Value; percent: string | null }[]
  rows: Row[]
}

interface Refresh {
  updated_at: string | null
  failures: { ticker: string; reason: 'not_found' | 'unavailable' }[]
}

export interface TickerData {
  ticker: string
  name: string | null
  kind: string | null
  price: string
  currency: Currency
}

const FIVE_MINUTES = 5 * 60_000

export const usePortfolio = () =>
  useQuery({ queryKey: ['portfolio'], queryFn: () => api<PortfolioData>('/portfolio') })

/**
 * Keeps quotes up to date while the app is open. The portfolio shows up at once with the
 * saved prices; the server decides what expired.
 */
export function useQuotes() {
  const queries = useQueryClient()
  const renew = async (force: boolean) => {
    const result = await api<Refresh>(`/quotes/refresh?force=${force}`, 'POST')
    void queries.invalidateQueries({ queryKey: ['portfolio'] })
    return result
  }
  const automatic = useQuery({
    queryKey: ['quotes'],
    queryFn: () => renew(false),
    staleTime: FIVE_MINUTES,
    refetchInterval: FIVE_MINUTES,
    retry: false,
  })
  const manual = useMutation({
    networkMode: 'always',
    mutationFn: () => renew(true),
    onSuccess: (result) => queries.setQueryData(['quotes'], result),
  })
  return {
    failures: automatic.data?.failures ?? [],
    error: manual.error ?? automatic.error,
    refreshing: automatic.isFetching || manual.isPending,
    refresh: () => manual.mutate(),
  }
}

export const useTickerLookup = () =>
  useMutation({
    networkMode: 'always',
    mutationFn: ({ ticker, categoryId }: { ticker: string; categoryId: number }) =>
      api<TickerData>(`/market/ticker?${new URLSearchParams({ ticker, category_id: String(categoryId) })}`),
  })
