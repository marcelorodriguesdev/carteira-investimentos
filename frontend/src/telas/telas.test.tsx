import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { FormAtivo } from '../componentes/FormAtivo'
import type { Categoria } from '../api/categorias'
import { Metas } from './Metas'

const CATEGORIAS = [
  ['stocks', 'Stocks', '35.00', 'USD'],
  ['renda-fixa-br', 'Renda Fixa BR', '60.00', 'BRL'],
  ['cripto', 'Cripto', '5.00', 'USD'],
  ['acoes-brasileiras', 'Ações Brasileiras', '0.00', 'BRL'],
].map(([slug, nome, meta_percentual, moeda_base], i) => ({
  id: i + 1, slug, nome, meta_percentual, moeda_base, cor: 'azul', ordem: i,
})) as Categoria[]

const enviados: { url: string; metodo: string; corpo: unknown }[] = []

beforeEach(() => {
  enviados.length = 0
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  vi.stubGlobal('fetch', async (url: string, opcoes: RequestInit = {}) => {
    if (opcoes.method !== 'GET') {
      enviados.push({ url, metodo: opcoes.method!, corpo: JSON.parse(String(opcoes.body)) })
    }
    return Response.json(url === '/api/tags' ? [] : CATEGORIAS)
  })
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

function montar(tela: ReactNode) {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter>{tela}</MemoryRouter>
    </QueryClientProvider>,
  )
}

it('Metas só salva em 100% e ajusta as outras', async () => {
  montar(<Metas />)
  const salvar = () => screen.getByRole<HTMLButtonElement>('button', { name: 'Salvar' })
  const stocks = await screen.findByRole('slider', { name: /Stocks/ })
  expect(salvar().disabled).toBe(true)

  fireEvent.change(stocks, { target: { value: '50' } })
  expect(screen.getByRole('status').textContent).toContain('Passou 15%')
  expect(salvar().disabled).toBe(true)

  fireEvent.click(screen.getByRole('button', { name: /Manter Stocks/ }))
  fireEvent.click(salvar())
  await waitFor(() => expect(enviados).toHaveLength(1))
  expect(enviados[0]!.corpo).toEqual([
    { categoria_id: 1, meta_percentual: '50' },
    { categoria_id: 2, meta_percentual: '46' },
    { categoria_id: 3, meta_percentual: '4' },
    { categoria_id: 4, meta_percentual: '0' },
  ])
})

it('FormAtivo valida e envia decimais como texto', async () => {
  const aoTerminar = vi.fn()
  montar(<FormAtivo categorias={CATEGORIAS} categoriaInicial={3} aoTerminar={aoTerminar} />)
  fireEvent.change(screen.getByLabelText('Nome'), { target: { value: 'Bitcoin' } })
  fireEvent.change(screen.getByLabelText('Ticker'), { target: { value: 'btc' } })
  fireEvent.change(screen.getByLabelText('Quantidade'), { target: { value: '1.234' } })
  fireEvent.click(screen.getByRole('button', { name: 'Adicionar' }))
  expect(screen.getByText(/Use vírgula/)).toBeTruthy()
  expect(enviados).toHaveLength(0)

  fireEvent.change(screen.getByLabelText('Quantidade'), { target: { value: '0,01234567' } })
  fireEvent.click(screen.getByRole('button', { name: 'Adicionar' }))
  await waitFor(() => expect(aoTerminar).toHaveBeenCalled())
  expect(enviados[0]!.corpo).toMatchObject({
    categoria_id: 3, ticker: 'btc', subtipo: 'cripto', modo_preco: 'mercado',
    quantidade: '0.01234567', nota: null, valor_atual_manual: null,
  })
})
