import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { Color } from '../lib/colors'
import type { Currency } from '../lib/format'
import { api } from './client'

export type CategorySlug = 'stocks' | 'br-fixed-income' | 'crypto' | 'br-stocks'

export interface Category {
  id: number
  slug: CategorySlug
  name: string
  target_percent: string
  base_currency: Currency
  color: Color
  position: number
}

const KEY = ['categories']

export function useCategories() {
  return useQuery({ queryKey: KEY, queryFn: () => api<Category[]>('/categories') })
}

export function useSaveTargets() {
  const queries = useQueryClient()
  return useMutation({
    networkMode: 'always',
    mutationFn: (targets: { category_id: number; target_percent: string }[]) =>
      api<Category[]>('/categories/targets', 'PUT', targets),
    onSuccess: (categories) => {
      queries.setQueryData(KEY, categories)
      void queries.invalidateQueries({ queryKey: ['portfolio'] }) // the deviations change too
    },
  })
}
