import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ProvedorMoeda } from '../lib/moeda'
import { Carteira } from './Carteira'

const agora = new Date().toISOString()
const ativo = {
  id: 1, categoria_id: 1, nome: 'Vanguard', ticker: 'VOO', subtipo: 'etf', modo_preco: 'mercado',
  quantidade: '2.0', preco_manual: null, valor_atual_manual: null, moeda: 'USD', nota: '9.00',
  ativo_em_watchlist: false, valor_aplicado: null, vencimento: null, indexador: null, atualizado_em: agora, tags: [],
}
const respostas: Record<string, unknown> = {
  '/api/categorias': [
    { id: 1, slug: 'stocks', nome: 'Stocks', meta_percentual: '100', moeda_base: 'USD', cor: 'azul', ordem: 1 },
  ],
  '/api/tags': [],
  '/api/cotacoes/atualizar?forcar=false': {
    atualizado_em: agora, falhas: [{ ticker: 'SUMIU', motivo: 'nao_encontrado' }],
  },
  '/api/carteira': {
    total: { brl: '6000.00', usd: '1200.00' },
    cambio: { valor: '5', atualizado_em: agora, atrasado: false },
    cotacoes_em: agora,
    sem_preco: 1,
    categorias: [{ categoria_id: 1, total: { brl: '6000.00', usd: '1200.00' }, percentual: '100.00' }],
    linhas: [
      {
        ativo: { ...ativo, id: 2, nome: 'Sumido', ticker: 'SUMIU' },
        preco: null, valor: null, percentual_categoria: null, percentual_carteira: null,
      },
      {
        ativo,
        preco: { valor: '600', origem: 'yahoo', atualizado_em: agora, atrasado: false },
        valor: { brl: '6000.00', usd: '1200.00' }, percentual_categoria: '100.00', percentual_carteira: '100.00',
      },
    ],
  },
}

beforeEach(() => {
  vi.stubGlobal('fetch', async (url: string) => Response.json(respostas[url]))
  vi.stubGlobal('localStorage', { getItem: () => null, setItem: () => {} })
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

it('o seletor muda os totais, mas o ativo mantém a moeda nativa em destaque', async () => {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <ProvedorMoeda>
        <MemoryRouter>
          <Carteira />
        </MemoryRouter>
      </ProvedorMoeda>
    </QueryClientProvider>,
  )
  const linha = await screen.findByRole('button', { name: /Vanguard/ })
  const total = () => screen.getByText('Total').nextElementSibling!.textContent
  const naLinha = () => linha.textContent!.match(/US\$\s1,200\.00.*R\$\s6\.000,00/)

  expect(total()).toBe('R$\u00a06.000,00')
  expect(naLinha()).toBeTruthy()
  fireEvent.click(screen.getByRole('radio', { name: 'US$' }))
  expect(total()).toBe('US$\u00a01,200.00')
  expect(naLinha()).toBeTruthy()

  // Quem tem valor vem antes; quem está sem preço é avisado.
  const linhas = screen.getAllByRole('listitem').map((l) => l.textContent)
  expect(linhas[0]).toContain('Vanguard')
  expect(linhas[1]).toContain('Sem preço')
  expect(await screen.findByText(/não tem preço para SUMIU/)).toBeTruthy()
  expect(await screen.findByText(/1 ativo está sem preço/)).toBeTruthy()
})
