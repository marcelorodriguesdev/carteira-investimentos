import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { AssetForm } from '../components/AssetForm'
import type { Category } from '../api/categories'
import { Targets } from './Targets'

const CATEGORIES = [
  ['stocks', 'Stocks', '35.00', 'USD'],
  ['br-fixed-income', 'Renda Fixa BR', '60.00', 'BRL'],
  ['crypto', 'Cripto', '5.00', 'USD'],
  ['br-stocks', 'Ações Brasileiras', '0.00', 'BRL'],
].map(([slug, name, target_percent, base_currency], i) => ({
  id: i + 1, slug, name, target_percent, base_currency, color: 'blue', position: i,
})) as Category[]

const sent: { url: string; method: string; body: unknown }[] = []

beforeEach(() => {
  sent.length = 0
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  vi.stubGlobal('fetch', async (url: string, options: RequestInit = {}) => {
    if (options.method !== 'GET') {
      sent.push({ url, method: options.method!, body: JSON.parse(String(options.body)) })
    }
    return Response.json(url === '/api/tags' ? [] : CATEGORIES)
  })
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

function build(screen: ReactNode) {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter>{screen}</MemoryRouter>
    </QueryClientProvider>,
  )
}

it('Targets only saves at 100% and adjusts the others', async () => {
  build(<Targets />)
  const save = () => screen.getByRole<HTMLButtonElement>('button', { name: 'Salvar' })
  const stocks = await screen.findByRole('slider', { name: /Stocks/ })
  expect(save().disabled).toBe(true)

  fireEvent.change(stocks, { target: { value: '50' } })
  expect(screen.getByRole('status').textContent).toContain('Passou 15%')
  expect(save().disabled).toBe(true)

  fireEvent.click(screen.getByRole('button', { name: /Manter Stocks/ }))
  fireEvent.click(save())
  await waitFor(() => expect(sent).toHaveLength(1))
  expect(sent[0]!.body).toEqual([
    { category_id: 1, target_percent: '50' },
    { category_id: 2, target_percent: '46' },
    { category_id: 3, target_percent: '4' },
    { category_id: 4, target_percent: '0' },
  ])
})

it('AssetForm validates and sends decimals as text', async () => {
  const onDone = vi.fn()
  build(<AssetForm categories={CATEGORIES} initialCategory={3} onDone={onDone} />)
  fireEvent.change(screen.getByLabelText('Nome'), { target: { value: 'Bitcoin' } })
  fireEvent.change(screen.getByLabelText('Ticker'), { target: { value: 'btc' } })
  fireEvent.change(screen.getByLabelText('Quantidade'), { target: { value: '1.234' } })
  fireEvent.click(screen.getByRole('button', { name: 'Adicionar' }))
  expect(screen.getByText(/Use vírgula/)).toBeTruthy()
  expect(sent).toHaveLength(0)

  fireEvent.change(screen.getByLabelText('Quantidade'), { target: { value: '0,01234567' } })
  fireEvent.click(screen.getByRole('button', { name: 'Adicionar' }))
  await waitFor(() => expect(onDone).toHaveBeenCalled())
  expect(sent[0]!.body).toMatchObject({
    category_id: 3, ticker: 'btc', subtype: 'crypto', pricing_mode: 'market',
    quantity: '0.01234567', rating: null, manual_value: null,
  })
})
