import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { Currency } from '../lib/format'
import { api } from './client'

export interface Component {
  key: string
  name: string
  weight: string
  points: string
  details: { name: string; text: string; points: string | null }[]
  warning: string | null
}

interface ItemBase {
  asset_id: number
  name: string
  ticker: string | null
  currency: Currency
  price: string | null
  amount_brl: string
  native_amount: string
  /** null for manually valued assets. */
  quantity: string | null
}

export interface SimulatedItem extends ItemBase {
  category_id: number
  whole_shares: boolean
  reason: string
  score: string | null
  components: Component[]
  no_fundamentals: boolean
  incomplete_data: boolean
}

export interface Simulation {
  amount_brl: string
  fx_rate: { value: string; updated_at: string; stale: boolean }
  unallocated: string
  categories: {
    category_id: number
    target: string
    current_percent: string
    percent_after: string
    value: string
  }[]
  items: SimulatedItem[]
  warnings: string[]
}

export interface ReviewedItem extends ItemBase {
  entered_amount: string
}

export interface Review {
  fx_rate: string
  total_brl: string
  items: ReviewedItem[]
  warnings: string[]
}

export interface NewContribution {
  key: string
  fx_rate: string
  items: { asset_id: number; amount_brl: string; price: string | null; score: string | null; reason: string }[]
}

export interface Contribution {
  id: number
  data: string
  total_brl: string
  fx_rate_used: string
  status: 'confirmed' | 'undone'
  can_undo: boolean
  items: (ItemBase & { reason: string })[]
}

export type EngineSettings = Record<string, string | boolean>

export const useSimulate = () =>
  useMutation({
    networkMode: 'always',
    mutationFn: (value: string) => api<Simulation>('/contributions/simulate', 'POST', { amount_brl: value }),
  })

/** The server works out shares and final amounts, so the review shows exactly what will be saved. */
export const useReview = (items: { asset_id: number; amount_brl: string }[], fx_rate: string | null, enabled: boolean) =>
  useQuery({
    queryKey: ['review', items, fx_rate],
    queryFn: () => api<Review>('/contributions/review', 'POST', { fx_rate, items }),
    enabled: enabled && fx_rate !== null && items.length > 0,
    placeholderData: keepPreviousData,
    gcTime: 0,
    retry: false,
  })

export const useContributions = () => useQuery({ queryKey: ['contributions'], queryFn: () => api<Contribution[]>('/contributions') })

function useContributionChange<T>(submit: (data: T) => Promise<Contribution>) {
  const queries = useQueryClient()
  return useMutation({
    networkMode: 'always',
    mutationFn: submit,
    onSuccess: () =>
      Promise.all([
        queries.invalidateQueries({ queryKey: ['portfolio'] }),
        queries.invalidateQueries({ queryKey: ['contributions'] }),
      ]),
  })
}

export const useConfirmContribution = () =>
  useContributionChange((data: NewContribution) => api<Contribution>('/contributions', 'POST', data))
export const useUndoContribution = () =>
  useContributionChange((id: number) => api<Contribution>(`/contributions/${id}/undo`, 'POST'))

const KEY = ['contribution-settings']

export const useSettings = () =>
  useQuery({
    queryKey: KEY,
    queryFn: () => api<{ current: EngineSettings; default: EngineSettings }>('/settings/contribution'),
  })

export function useSaveSettings() {
  const queries = useQueryClient()
  return useMutation({
    networkMode: 'always',
    mutationFn: (data: EngineSettings) =>
      api<{ current: EngineSettings; default: EngineSettings }>('/settings/contribution', 'PUT', data),
    onSuccess: (data) => queries.setQueryData(KEY, data),
  })
}
