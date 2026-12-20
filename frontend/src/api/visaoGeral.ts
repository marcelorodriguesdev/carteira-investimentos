import { useQuery } from '@tanstack/react-query'
import type { Tag } from './ativos'
import type { DadosCarteira, Valor } from './carteira'
import { api } from './cliente'

export interface Variacao {
  /** Dia do registro usado na comparação. */
  desde: string | null
  rendimento: Valor
  percentual: Valor
  crescimento: Valor
}

export interface Movimento {
  ativo_id: number
  nome: string
  ticker: string
  percentual: string
}

export interface PontoEvolucao {
  data: string
  brl: string
  usd: string
}

export interface DadosVisaoGeral extends Pick<DadosCarteira, 'total' | 'cambio' | 'cotacoes_em' | 'sem_preco'> {
  total_ativos: number
  variacoes: Record<'dia' | 'mes' | 'inicio', Variacao>
  categorias: { categoria_id: number; total: Valor; percentual: string | null; meta: string; desvio: string | null }[]
  altas: Movimento[]
  baixas: Movimento[]
  tags: { tag: Tag | null; total: Valor; percentual: string | null }[]
  evolucao: PontoEvolucao[]
}

/** Fica sob a chave "carteira": toda alteração de ativo ou cotação também renova esta tela. */
export const useVisaoGeral = () =>
  useQuery({ queryKey: ['carteira', 'visao-geral'], queryFn: () => api<DadosVisaoGeral>('/visao-geral') })
