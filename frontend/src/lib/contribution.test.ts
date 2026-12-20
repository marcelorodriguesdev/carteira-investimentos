import { expect, it } from 'vitest'
import { createKeyring, describeDifference, parseAmount, sumValues } from './contribution'

it('adds the fields without floating point errors', () => {
  expect(sumValues(['0,10', '0,20', '', 'abc']).toFixed()).toBe('0.3')
  expect(parseAmount('abc')).toBeNull()
  expect(parseAmount(' ')).toBe('0')
})

it('describes the difference to the contribution', () => {
  expect(describeDifference(sumValues(['1.000,00']), '1000.00')).toBeNull()
  expect(describeDifference(sumValues(['900']), '1000')).toBe('R$\u00a0100,00 sem destino')
  expect(describeDifference(sumValues(['1000,50']), '1000')).toBe('R$\u00a00,50 acima do aporte')
})

it('the key only changes with the content or after saving', () => {
  let n = 0
  const keyring = createKeyring(() => `c${++n}`)
  expect([keyring.keyFor({ a: 1 }), keyring.keyFor({ a: 1 }), keyring.keyFor({ a: 2 })]).toEqual(['c1', 'c1', 'c2'])
  keyring.forget()
  expect(keyring.keyFor({ a: 2 })).toBe('c3')
})
