import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { Moeda } from '../lib/formato'
import { api } from './cliente'

export interface Componente {
  chave: string
  nome: string
  peso: string
  pontos: string
  detalhes: { nome: string; texto: string; pontos: string | null }[]
  aviso: string | null
}

interface ItemBase {
  ativo_id: number
  nome: string
  ticker: string | null
  moeda: Moeda
  preco: string | null
  valor_brl: string
  valor_nativo: string
  /** null em ativos de valor manual. */
  quantidade: string | null
}

export interface ItemSimulado extends ItemBase {
  categoria_id: number
  cotas_inteiras: boolean
  motivo: string
  score: string | null
  componentes: Componente[]
  sem_fundamentos: boolean
  dados_incompletos: boolean
}

export interface Simulacao {
  valor_brl: string
  cambio: { valor: string; atualizado_em: string; atrasado: boolean }
  nao_alocado: string
  categorias: {
    categoria_id: number
    meta: string
    percentual_atual: string
    percentual_depois: string
    valor: string
  }[]
  itens: ItemSimulado[]
  avisos: string[]
}

export interface ItemRevisado extends ItemBase {
  valor_informado: string
}

export interface Revisao {
  cambio: string
  total_brl: string
  itens: ItemRevisado[]
  avisos: string[]
}

export interface AporteNovo {
  chave: string
  cambio: string
  itens: { ativo_id: number; valor_brl: string; preco: string | null; score: string | null; motivo: string }[]
}

export interface Aporte {
  id: number
  data: string
  valor_total_brl: string
  cambio_usado: string
  status: 'confirmado' | 'desfeito'
  pode_desfazer: boolean
  itens: (ItemBase & { motivo: string })[]
}

export type Configuracao = Record<string, string | boolean>

export const useSimular = () =>
  useMutation({
    networkMode: 'always',
    mutationFn: (valor: string) => api<Simulacao>('/aportes/simular', 'POST', { valor_brl: valor }),
  })

/** O servidor calcula cotas e valores finais, para a revisão mostrar exatamente o que será gravado. */
export const useRevisao = (itens: { ativo_id: number; valor_brl: string }[], cambio: string | null, ligada: boolean) =>
  useQuery({
    queryKey: ['revisao', itens, cambio],
    queryFn: () => api<Revisao>('/aportes/revisar', 'POST', { cambio, itens }),
    enabled: ligada && cambio !== null && itens.length > 0,
    placeholderData: keepPreviousData,
    gcTime: 0,
    retry: false,
  })

export const useAportes = () => useQuery({ queryKey: ['aportes'], queryFn: () => api<Aporte[]>('/aportes') })

function useMudancaDeAporte<T>(enviar: (dados: T) => Promise<Aporte>) {
  const consultas = useQueryClient()
  return useMutation({
    networkMode: 'always',
    mutationFn: enviar,
    onSuccess: () =>
      Promise.all([
        consultas.invalidateQueries({ queryKey: ['carteira'] }),
        consultas.invalidateQueries({ queryKey: ['aportes'] }),
      ]),
  })
}

export const useConfirmarAporte = () =>
  useMudancaDeAporte((dados: AporteNovo) => api<Aporte>('/aportes', 'POST', dados))
export const useDesfazerAporte = () =>
  useMudancaDeAporte((id: number) => api<Aporte>(`/aportes/${id}/desfazer`, 'POST'))

const CHAVE = ['configuracao-aporte']

export const useConfiguracao = () =>
  useQuery({
    queryKey: CHAVE,
    queryFn: () => api<{ atual: Configuracao; padrao: Configuracao }>('/configuracoes/aporte'),
  })

export function useSalvarConfiguracao() {
  const consultas = useQueryClient()
  return useMutation({
    networkMode: 'always',
    mutationFn: (dados: Configuracao) =>
      api<{ atual: Configuracao; padrao: Configuracao }>('/configuracoes/aporte', 'PUT', dados),
    onSuccess: (dados) => consultas.setQueryData(CHAVE, dados),
  })
}
