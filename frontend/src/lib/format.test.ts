import { describe, expect, it } from 'vitest'
import { describeDeviation, signedMoney, formatMoney, formatPercent, formatPrice, formatQuantity, parseDecimal, toField, signedPercent } from './format'

describe('formatMoney', () => {
  it.each([
    ['1234.56', 'BRL', 'R$\u00a01.234,56'],
    ['1234.56', 'USD', 'US$\u00a01,234.56'],
    ['999', 'BRL', 'R$\u00a0999,00'],
    ['-1234567.8', 'BRL', '−R$\u00a01.234.567,80'],
    ['1.005', 'BRL', 'R$\u00a01,01'],
    ['-0.001', 'USD', 'US$\u00a00.00'],
    ['98765432109876543.21', 'BRL', 'R$\u00a098.765.432.109.876.543,21'],
  ] as const)('%s em %s', (value, currency, expected) => {
    expect(formatMoney(value, currency)).toBe(expected)
  })
})

it.each([
  ['35.00', '35%'],
  ['12.50', '12,5%'],
  ['-2.126', '−2,13%'],
  ['0', '0%'],
])('formatarPercentual %s', (value, expected) => {
  expect(formatPercent(value)).toBe(expected)
})

describe('parseDecimal', () => {
  it.each([
    ['1234,56', 2, '1234.56'],
    ['1.234,56', 2, '1234.56'],
    ['R$ 1.234', 2, '1234'],
    ['1234.5', 2, '1234.5'],
    ['1.234.567', 8, '1234567'],
    ['0.015', 8, '0.015'],
    ['0,00000001', 8, '0.00000001'],
    ['0', 2, '0'],
    ['1.234', 8, null], // ambiguous
    ['1,234.56', 2, null],
    ['12.34,5', 2, null],
    ['1,005', 2, null],
    ['-1', 2, null],
    ['abc', 2, null],
    ['', 2, null],
  ])('%s com %i casas', (text, places, expected) => {
    expect(parseDecimal(text, places)).toBe(expected)
  })
})

it('quantity and field', () => {
  expect(formatQuantity('1234.500000')).toBe('1.234,5')
  expect(toField('1234.500000')).toBe('1234,5')
  expect(toField('0.000000010000')).toBe('0,00000001')
  expect(toField(null)).toBe('')
})

it.each([
  ['670.7', 'USD', 'US$\u00a0670.70'],
  ['0.5', 'BRL', 'R$\u00a00,50'],
  ['0.0000081234', 'USD', 'US$\u00a00.000008123'],
] as const)('formatarPreco %s', (value, currency, expected) => {
  expect(formatPrice(value, currency)).toBe(expected)
})

it('signs and deviations', () => {
  expect(signedMoney('10', 'BRL')).toBe('+R$\u00a010,00')
  expect(signedMoney('-10', 'USD')).toBe('−US$\u00a010.00')
  expect(signedMoney('0.001', 'BRL')).toBe('R$\u00a00,00')
  expect(signedPercent('1.50')).toBe('+1,5%')
  expect(describeDeviation('2.14')).toBe('2,1 p.p. acima da meta')
  expect(describeDeviation('-3')).toBe('3 p.p. abaixo da meta')
  expect(describeDeviation('0.04')).toBe('Na meta')
})
