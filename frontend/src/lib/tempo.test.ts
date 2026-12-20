import { expect, it } from 'vitest'
import { haQuanto } from './tempo'

const agora = Date.parse('2026-12-20T12:00:00Z')

it.each([
  ['2026-12-20T11:59:30Z', 'agora'],
  ['2026-12-20T12:00:10Z', 'agora'], // relógios diferentes
  ['2026-12-20T11:55:00Z', 'há 5 min'],
  ['2026-12-20T09:30:00Z', 'há 2 h'],
])('%s', (iso, esperado) => expect(haQuanto(iso, agora)).toBe(esperado))

it('usa a data depois de um dia', () => {
  expect(haQuanto('2026-12-18T12:00:00Z', agora)).toMatch(/^em 18 de dez/)
})
