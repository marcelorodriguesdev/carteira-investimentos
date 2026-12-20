import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { Cor } from '../lib/cores'
import type { Moeda } from '../lib/formato'
import { api } from './cliente'

export type Subtipo = 'acao' | 'etf' | 'fii' | 'cripto' | 'renda_fixa'
export type ModoPreco = 'mercado' | 'manual'

export interface Tag {
  id: number
  nome: string
  cor: Cor
}

export interface AtivoEdicao {
  categoria_id: number
  nome: string
  ticker: string | null
  subtipo: Subtipo
  quantidade: string
  nota: string | null
  ativo_em_watchlist: boolean
  valor_aplicado: string | null
  vencimento: string | null
  indexador: string | null
  tag_ids: number[]
}

export interface AtivoNovo extends AtivoEdicao {
  modo_preco: ModoPreco
  valor_atual_manual: string | null
}

export interface Ativo extends Omit<AtivoNovo, 'tag_ids'> {
  id: number
  moeda: Moeda
  atualizado_em: string
  tags: Tag[]
}

export interface ValorManual {
  id: number
  data: string
  valor: string
  origem: 'cadastro' | 'rendimento' | 'aporte' | 'resgate'
}

export const useAtivos = () => useQuery({ queryKey: ['ativos'], queryFn: () => api<Ativo[]>('/ativos') })

export const useTags = () =>
  useQuery({ queryKey: ['tags'], queryFn: () => api<(Tag & { total_ativos: number })[]>('/tags') })

/** Fica sob a chave "ativos" para ser renovado junto com eles. */
export const useValores = (id: number) =>
  useQuery({ queryKey: ['ativos', id, 'valores'], queryFn: () => api<ValorManual[]>(`/ativos/${id}/valores`) })

/** Ativos e tags aparecem um no outro, então qualquer alteração renova os dois. */
function useAlteracao<E, S>(executar: (entrada: E) => Promise<S>) {
  const consultas = useQueryClient()
  return useMutation({
    networkMode: 'always',
    mutationFn: executar,
    onSuccess: () =>
      Promise.all([
        consultas.invalidateQueries({ queryKey: ['ativos'] }),
        consultas.invalidateQueries({ queryKey: ['tags'] }),
      ]),
  })
}

export const useCriarAtivo = () => useAlteracao((dados: AtivoNovo) => api<Ativo>('/ativos', 'POST', dados))

export const useEditarAtivo = (id: number) =>
  useAlteracao((dados: AtivoEdicao) => api<Ativo>(`/ativos/${id}`, 'PUT', dados))

export const useRemoverAtivo = (id: number) => useAlteracao(() => api(`/ativos/${id}`, 'DELETE'))

export const useAtualizarValor = (id: number) =>
  useAlteracao((dados: { valor: string; movimentacao: boolean }) =>
    api<Ativo>(`/ativos/${id}/valores`, 'POST', dados),
  )

export const useDesfazerValor = (id: number) =>
  useAlteracao((valorId: number) => api<Ativo>(`/ativos/${id}/valores/${valorId}`, 'DELETE'))

export const useCriarTag = () => useAlteracao((nome: string) => api<Tag>('/tags', 'POST', { nome }))

export const useEditarTag = () =>
  useAlteracao(({ id, ...dados }: Tag) => api<Tag>(`/tags/${id}`, 'PUT', dados))

export const useRemoverTag = () => useAlteracao((id: number) => api(`/tags/${id}`, 'DELETE'))
