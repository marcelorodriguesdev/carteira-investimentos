import { expect, it } from 'vitest'
import { criarChaveiro, descreverDiferenca, lerValor, somarValores } from './aporte'

it('soma os campos sem erro de ponto flutuante', () => {
  expect(somarValores(['0,10', '0,20', '', 'abc']).toFixed()).toBe('0.3')
  expect(lerValor('abc')).toBeNull()
  expect(lerValor(' ')).toBe('0')
})

it('descreve a diferença para o aporte', () => {
  expect(descreverDiferenca(somarValores(['1.000,00']), '1000.00')).toBeNull()
  expect(descreverDiferenca(somarValores(['900']), '1000')).toBe('R$\u00a0100,00 sem destino')
  expect(descreverDiferenca(somarValores(['1000,50']), '1000')).toBe('R$\u00a00,50 acima do aporte')
})

it('a chave só muda com o conteúdo ou depois de gravar', () => {
  let n = 0
  const chaveiro = criarChaveiro(() => `c${++n}`)
  expect([chaveiro.chaveDe({ a: 1 }), chaveiro.chaveDe({ a: 1 }), chaveiro.chaveDe({ a: 2 })]).toEqual(['c1', 'c1', 'c2'])
  chaveiro.esquecer()
  expect(chaveiro.chaveDe({ a: 2 })).toBe('c3')
})
