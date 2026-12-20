import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { Moeda } from '../lib/formato'
import type { Ativo } from './ativos'
import { api } from './cliente'

/** null quando falta câmbio para converter. */
export interface Valor {
  brl: string | null
  usd: string | null
}

export interface Preco {
  valor: string
  origem: 'yahoo' | 'manual'
  atualizado_em: string | null
  atrasado: boolean
}

export interface Linha {
  ativo: Ativo
  preco: Preco | null
  valor: Valor | null
  percentual_categoria: string | null
  percentual_carteira: string | null
}

export interface DadosCarteira {
  total: Valor
  cambio: { valor: string; atualizado_em: string; atrasado: boolean } | null
  cotacoes_em: string | null
  sem_preco: number
  categorias: { categoria_id: number; total: Valor; percentual: string | null }[]
  linhas: Linha[]
}

interface Atualizacao {
  atualizado_em: string | null
  falhas: { ticker: string; motivo: 'nao_encontrado' | 'indisponivel' }[]
}

export interface DadosTicker {
  ticker: string
  nome: string | null
  tipo: string | null
  preco: string
  moeda: Moeda
}

const CINCO_MINUTOS = 5 * 60_000

export const useCarteira = () =>
  useQuery({ queryKey: ['carteira'], queryFn: () => api<DadosCarteira>('/carteira') })

/**
 * Mantém as cotações em dia enquanto o app está aberto. A carteira aparece na hora com os
 * preços salvos; quem decide o que venceu é o servidor.
 */
export function useCotacoes() {
  const consultas = useQueryClient()
  const renovar = async (forcar: boolean) => {
    const resultado = await api<Atualizacao>(`/cotacoes/atualizar?forcar=${forcar}`, 'POST')
    void consultas.invalidateQueries({ queryKey: ['carteira'] })
    return resultado
  }
  const automatica = useQuery({
    queryKey: ['cotacoes'],
    queryFn: () => renovar(false),
    staleTime: CINCO_MINUTOS,
    refetchInterval: CINCO_MINUTOS,
    retry: false,
  })
  const manual = useMutation({
    networkMode: 'always',
    mutationFn: () => renovar(true),
    onSuccess: (resultado) => consultas.setQueryData(['cotacoes'], resultado),
  })
  return {
    falhas: automatica.data?.falhas ?? [],
    erro: manual.error ?? automatica.error,
    atualizando: automatica.isFetching || manual.isPending,
    atualizar: () => manual.mutate(),
  }
}

export const useConsultaTicker = () =>
  useMutation({
    networkMode: 'always',
    mutationFn: ({ ticker, categoriaId }: { ticker: string; categoriaId: number }) =>
      api<DadosTicker>(`/mercado/ticker?${new URLSearchParams({ ticker, categoria_id: String(categoriaId) })}`),
  })
