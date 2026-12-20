import { expect, it } from 'vitest'
import { filterPeriod } from './dates'

const points = ['2025-03-30', '2025-04-01', '2026-02-27', '2026-02-28', '2026-03-31'].map((data) => ({ data }))
const dates = (period: Parameters<typeof filterPeriod>[1]) =>
  filterPeriod(points, period, new Date(2026, 2, 31, 9)).map((p) => p.data)

it('filters by period, including at month end', () => {
  expect(dates('1M')).toEqual(['2026-02-28', '2026-03-31'])
  expect(dates('6M')).toEqual(['2026-02-27', '2026-02-28', '2026-03-31'])
  expect(dates('1A')).toEqual(['2025-04-01', '2026-02-27', '2026-02-28', '2026-03-31'])
  expect(dates('tudo')).toHaveLength(5)
})
