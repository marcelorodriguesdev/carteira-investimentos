import { expect, it } from 'vitest'
import { timeAgo } from './time'

const now = Date.parse('2026-12-20T12:00:00Z')

it.each([
  ['2026-12-20T11:59:30Z', 'agora'],
  ['2026-12-20T12:00:10Z', 'agora'], // different clocks
  ['2026-12-20T11:55:00Z', 'há 5 min'],
  ['2026-12-20T09:30:00Z', 'há 2 h'],
])('%s', (iso, expected) => expect(timeAgo(iso, now)).toBe(expected))

it('uses the date after one day', () => {
  expect(timeAgo('2026-12-18T12:00:00Z', now)).toMatch(/^em 18 de dez/)
})
