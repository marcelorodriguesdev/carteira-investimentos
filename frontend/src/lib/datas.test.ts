import { expect, it } from 'vitest'
import { filtrarPeriodo } from './datas'

const pontos = ['2025-03-30', '2025-04-01', '2026-02-27', '2026-02-28', '2026-03-31'].map((data) => ({ data }))
const datas = (periodo: Parameters<typeof filtrarPeriodo>[1]) =>
  filtrarPeriodo(pontos, periodo, new Date(2026, 2, 31, 9)).map((p) => p.data)

it('filtra por período, inclusive no fim do mês', () => {
  expect(datas('1M')).toEqual(['2026-02-28', '2026-03-31'])
  expect(datas('6M')).toEqual(['2026-02-27', '2026-02-28', '2026-03-31'])
  expect(datas('1A')).toEqual(['2025-04-01', '2026-02-27', '2026-02-28', '2026-03-31'])
  expect(datas('tudo')).toHaveLength(5)
})
