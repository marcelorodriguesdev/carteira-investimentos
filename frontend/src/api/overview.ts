import { useQuery } from '@tanstack/react-query'
import type { Tag } from './assets'
import type { PortfolioData, Value } from './portfolio'
import { api } from './client'

export interface Change {
  /** Snapshot day used in the comparison. */
  since: string | null
  gain: Value
  percent: Value
  growth: Value
}

export interface Mover {
  asset_id: number
  name: string
  ticker: string
  percent: string
}

export interface HistoryPoint {
  data: string
  brl: string
  usd: string
}

export interface OverviewData extends Pick<PortfolioData, 'total' | 'fx_rate' | 'quotes_at' | 'missing_price'> {
  asset_count: number
  changes: Record<'day' | 'month' | 'start', Change>
  categories: { category_id: number; total: Value; percent: string | null; target: string; deviation: string | null }[]
  gainers: Mover[]
  losers: Mover[]
  tags: { tag: Tag | null; total: Value; percent: string | null }[]
  history: HistoryPoint[]
}

/** Lives under the "portfolio" key: any asset or quote change also renews this screen. */
export const useOverview = () =>
  useQuery({ queryKey: ['portfolio', 'overview'], queryFn: () => api<OverviewData>('/overview') })
