import { expect, it } from 'vitest'
import { ajustarRestante, TOTAL } from './metas'

it.each([
  ['reduz as outras na proporção', [5000, 6000, 500, 0], 0, [5000, 4600, 400, 0]],
  ['aumenta as outras na proporção', [1000, 6000, 2000, 0], 0, [1000, 6800, 2200, 0]],
  ['divide por igual quando as outras estão zeradas', [4000, 0, 0, 0], 0, [4000, 2000, 2000, 2000]],
  ['zera as outras quando a fixa é 100%', [3500, 10000, 500, 0], 1, [0, 10000, 0, 0]],
  ['aceita meta com casas decimais', [3333, 5000, 5000, 0], 0, [3333, 3367, 3300, 0]],
])('%s', (_, metas, fixa, esperado) => {
  const resultado = ajustarRestante(metas, fixa)
  expect(resultado).toEqual(esperado)
  expect(resultado.reduce((a, b) => a + b)).toBe(TOTAL)
})
