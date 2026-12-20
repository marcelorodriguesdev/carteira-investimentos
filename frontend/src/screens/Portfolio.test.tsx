import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { CurrencyProvider } from '../lib/currency'
import { Portfolio } from './Portfolio'

const now = new Date().toISOString()
const asset = {
  id: 1, category_id: 1, name: 'Vanguard', ticker: 'VOO', subtype: 'etf', pricing_mode: 'market',
  quantity: '2.0', manual_price: null, manual_value: null, currency: 'USD', rating: '9.00',
  on_watchlist: false, invested_amount: null, maturity: null, rate_index: null, updated_at: now, tags: [],
}
const responses: Record<string, unknown> = {
  '/api/categories': [
    { id: 1, slug: 'stocks', name: 'Stocks', target_percent: '100', base_currency: 'USD', color: 'blue', position: 1 },
  ],
  '/api/tags': [],
  '/api/quotes/refresh?force=false': {
    updated_at: now, failures: [{ ticker: 'SUMIU', reason: 'not_found' }],
  },
  '/api/portfolio': {
    total: { brl: '6000.00', usd: '1200.00' },
    fx_rate: { value: '5', updated_at: now, stale: false },
    quotes_at: now,
    missing_price: 1,
    categories: [{ category_id: 1, total: { brl: '6000.00', usd: '1200.00' }, percent: '100.00' }],
    rows: [
      {
        asset: { ...asset, id: 2, name: 'Sumido', ticker: 'SUMIU' },
        price: null, value: null, category_percent: null, portfolio_percent: null,
      },
      {
        asset,
        price: { value: '600', source: 'yahoo', updated_at: now, stale: false },
        value: { brl: '6000.00', usd: '1200.00' }, category_percent: '100.00', portfolio_percent: '100.00',
      },
    ],
  },
}

beforeEach(() => {
  vi.stubGlobal('fetch', async (url: string) => Response.json(responses[url]))
  vi.stubGlobal('localStorage', { getItem: () => null, setItem: () => {} })
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

it('the picker changes totals, but the asset keeps its native currency highlighted', async () => {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <CurrencyProvider>
        <MemoryRouter>
          <Portfolio />
        </MemoryRouter>
      </CurrencyProvider>
    </QueryClientProvider>,
  )
  const row = await screen.findByRole('button', { name: /Vanguard/ })
  const total = () => screen.getByText('Total').nextElementSibling!.textContent
  const inRow = () => row.textContent!.match(/US\$\s1,200\.00.*R\$\s6\.000,00/)

  expect(total()).toBe('R$\u00a06.000,00')
  expect(inRow()).toBeTruthy()
  fireEvent.click(screen.getByRole('radio', { name: 'US$' }))
  expect(total()).toBe('US$\u00a01,200.00')
  expect(inRow()).toBeTruthy()

  // Assets with a value come first; those without a price are flagged.
  const rows = screen.getAllByRole('listitem').map((l) => l.textContent)
  expect(rows[0]).toContain('Vanguard')
  expect(rows[1]).toContain('Sem preço')
  expect(await screen.findByText(/não tem preço para SUMIU/)).toBeTruthy()
  expect(await screen.findByText(/1 ativo está sem preço/)).toBeTruthy()
})
