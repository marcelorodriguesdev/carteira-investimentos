import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { Cor } from '../lib/cores'
import type { Moeda } from '../lib/formato'
import { api } from './cliente'

export type SlugCategoria = 'stocks' | 'renda-fixa-br' | 'cripto' | 'acoes-brasileiras'

export interface Categoria {
  id: number
  slug: SlugCategoria
  nome: string
  meta_percentual: string
  moeda_base: Moeda
  cor: Cor
  ordem: number
}

const CHAVE = ['categorias']

export function useCategorias() {
  return useQuery({ queryKey: CHAVE, queryFn: () => api<Categoria[]>('/categorias') })
}

export function useSalvarMetas() {
  const consultas = useQueryClient()
  return useMutation({
    networkMode: 'always',
    mutationFn: (metas: { categoria_id: number; meta_percentual: string }[]) =>
      api<Categoria[]>('/categorias/metas', 'PUT', metas),
    onSuccess: (categorias) => {
      consultas.setQueryData(CHAVE, categorias)
      void consultas.invalidateQueries({ queryKey: ['carteira'] }) // os desvios mudam junto
    },
  })
}
