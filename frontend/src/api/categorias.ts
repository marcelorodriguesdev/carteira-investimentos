import { useQuery } from '@tanstack/react-query'
import type { Moeda } from '../lib/formato'
import { buscar } from './cliente'

export type Cor = 'azul' | 'laranja' | 'roxo' | 'verde'

export interface Categoria {
  id: number
  slug: string
  nome: string
  meta_percentual: string
  moeda_base: Moeda
  cor: Cor
  ordem: number
}

export function useCategorias() {
  return useQuery({ queryKey: ['categorias'], queryFn: () => buscar<Categoria[]>('/categorias') })
}
