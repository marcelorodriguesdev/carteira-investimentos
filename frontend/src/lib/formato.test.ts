import { describe, expect, it } from 'vitest'
import { formatarDinheiro, formatarPercentual } from './formato'

describe('formatarDinheiro', () => {
  it.each([
    ['1234.56', 'BRL', 'R$\u00a01.234,56'],
    ['1234.56', 'USD', 'US$\u00a01,234.56'],
    ['999', 'BRL', 'R$\u00a0999,00'],
    ['-1234567.8', 'BRL', '−R$\u00a01.234.567,80'],
    ['1.005', 'BRL', 'R$\u00a01,01'],
    ['-0.001', 'USD', 'US$\u00a00.00'],
    ['98765432109876543.21', 'BRL', 'R$\u00a098.765.432.109.876.543,21'],
  ] as const)('%s em %s', (valor, moeda, esperado) => {
    expect(formatarDinheiro(valor, moeda)).toBe(esperado)
  })
})

it.each([
  ['35.00', '35%'],
  ['12.50', '12,5%'],
  ['-2.126', '−2,13%'],
  ['0', '0%'],
])('formatarPercentual %s', (valor, esperado) => {
  expect(formatarPercentual(valor)).toBe(esperado)
})
