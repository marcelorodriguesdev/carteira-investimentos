import { describe, expect, it } from 'vitest'
import { descreverDesvio, dinheiroComSinal, formatarDinheiro, formatarPercentual, formatarPreco, formatarQuantidade, lerDecimal, paraCampo, percentualComSinal } from './formato'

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

describe('lerDecimal', () => {
  it.each([
    ['1234,56', 2, '1234.56'],
    ['1.234,56', 2, '1234.56'],
    ['R$ 1.234', 2, '1234'],
    ['1234.5', 2, '1234.5'],
    ['1.234.567', 8, '1234567'],
    ['0.015', 8, '0.015'],
    ['0,00000001', 8, '0.00000001'],
    ['0', 2, '0'],
    ['1.234', 8, null], // ambíguo
    ['1,234.56', 2, null],
    ['12.34,5', 2, null],
    ['1,005', 2, null],
    ['-1', 2, null],
    ['abc', 2, null],
    ['', 2, null],
  ])('%s com %i casas', (texto, casas, esperado) => {
    expect(lerDecimal(texto, casas)).toBe(esperado)
  })
})

it('quantidade e campo', () => {
  expect(formatarQuantidade('1234.500000')).toBe('1.234,5')
  expect(paraCampo('1234.500000')).toBe('1234,5')
  expect(paraCampo('0.000000010000')).toBe('0,00000001')
  expect(paraCampo(null)).toBe('')
})

it.each([
  ['670.7', 'USD', 'US$\u00a0670.70'],
  ['0.5', 'BRL', 'R$\u00a00,50'],
  ['0.0000081234', 'USD', 'US$\u00a00.000008123'],
] as const)('formatarPreco %s', (valor, moeda, esperado) => {
  expect(formatarPreco(valor, moeda)).toBe(esperado)
})

it('sinais e desvios', () => {
  expect(dinheiroComSinal('10', 'BRL')).toBe('+R$\u00a010,00')
  expect(dinheiroComSinal('-10', 'USD')).toBe('−US$\u00a010.00')
  expect(dinheiroComSinal('0.001', 'BRL')).toBe('R$\u00a00,00')
  expect(percentualComSinal('1.50')).toBe('+1,5%')
  expect(descreverDesvio('2.14')).toBe('2,1 p.p. acima da meta')
  expect(descreverDesvio('-3')).toBe('3 p.p. abaixo da meta')
  expect(descreverDesvio('0.04')).toBe('Na meta')
})
