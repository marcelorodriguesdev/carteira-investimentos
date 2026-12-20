import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { Color } from '../lib/colors'
import type { Currency } from '../lib/format'
import { api } from './client'

export type Subtype = 'stock' | 'etf' | 'fii' | 'crypto' | 'fixed_income'
export type PricingMode = 'market' | 'manual'

export interface Tag {
  id: number
  name: string
  color: Color
}

export interface AssetUpdate {
  category_id: number
  name: string
  ticker: string | null
  subtype: Subtype
  quantity: string
  manual_price: string | null
  rating: string | null
  on_watchlist: boolean
  invested_amount: string | null
  /** Day the money was applied (YYYY-MM-DD). */
  applied_at: string | null
  maturity: string | null
  rate_index: string | null
  tag_ids: number[]
}

export interface NewAsset extends AssetUpdate {
  pricing_mode: PricingMode
  manual_value: string | null
}

export interface Asset extends Omit<NewAsset, 'tag_ids'> {
  id: number
  currency: Currency
  /** Share of the category in percent; null when the category splits by rating. */
  category_target: string | null
  updated_at: string
  tags: Tag[]
}

export interface ManualValue {
  id: number
  data: string
  value: string
  source: 'registration' | 'gain' | 'contribution' | 'withdrawal'
}

export const useTags = () =>
  useQuery({ queryKey: ['tags'], queryFn: () => api<(Tag & { asset_count: number })[]>('/tags') })

/** Lives under the "portfolio" key so it is renewed together with it. */
export const useValues = (id: number) =>
  useQuery({ queryKey: ['portfolio', id, 'values'], queryFn: () => api<ManualValue[]>(`/assets/${id}/values`) })

/** Assets and tags show up in each other, so any change renews both. */
function useMutationFor<E, S>(run: (entry: E) => Promise<S>) {
  const queries = useQueryClient()
  return useMutation({
    networkMode: 'always',
    mutationFn: run,
    onSuccess: () =>
      Promise.all([
        queries.invalidateQueries({ queryKey: ['portfolio'] }),
        queries.invalidateQueries({ queryKey: ['tags'] }),
      ]),
  })
}

export const useCreateAsset = () => useMutationFor((data: NewAsset) => api<Asset>('/assets', 'POST', data))

export const useUpdateAsset = (id: number) =>
  useMutationFor((data: AssetUpdate) => api<Asset>(`/assets/${id}`, 'PUT', data))

export const useRemoveAsset = (id: number) => useMutationFor(() => api(`/assets/${id}`, 'DELETE'))

export const useUpdateValue = (id: number) =>
  useMutationFor((data: { value: string; is_flow: boolean }) =>
    api<Asset>(`/assets/${id}/values`, 'POST', data),
  )

export const useUndoValue = (id: number) =>
  useMutationFor((valueId: number) => api<Asset>(`/assets/${id}/values/${valueId}`, 'DELETE'))

export const useCreateTag = () => useMutationFor((name: string) => api<Tag>('/tags', 'POST', { name }))

export const useUpdateTag = () =>
  useMutationFor(({ id, ...data }: Tag) => api<Tag>(`/tags/${id}`, 'PUT', data))

export const useRemoveTag = () => useMutationFor((id: number) => api(`/tags/${id}`, 'DELETE'))
