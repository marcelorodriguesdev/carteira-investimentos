import Decimal from 'decimal.js'

export type Moeda = 'BRL' | 'USD'
type Valor = Decimal | string

const SEPARADORES = { BRL: ['.', ','], USD: [',', '.'] } as const
const SIMBOLO = { BRL: 'R$', USD: 'US$' } as const

/** Agrupa a partir do texto decimal, sem passar por number. */
function agrupar(valor: Decimal, casas: number, [milhar, decimal]: readonly [string, string]) {
  const [inteiro = '0', fracao] = valor.abs().toFixed(casas, Decimal.ROUND_HALF_UP).split('.')
  const comMilhar = inteiro.replace(/\B(?=(\d{3})+$)/g, milhar)
  return fracao ? comMilhar + decimal + fracao : comMilhar
}

function negativo(valor: Decimal, casas: number) {
  return valor.toDecimalPlaces(casas, Decimal.ROUND_HALF_UP).lt(0)
}

/** R$ 1.234,56 ou US$ 1,234.56 */
export function formatarDinheiro(valor: Valor, moeda: Moeda) {
  const d = new Decimal(valor)
  return `${negativo(d, 2) ? '−' : ''}${SIMBOLO[moeda]}\u00a0${agrupar(d, 2, SEPARADORES[moeda])}`
}

/** 12,5%: sempre pt-BR, sem zeros à direita. */
export function formatarPercentual(valor: Valor, casas = 2) {
  const d = new Decimal(valor).toDecimalPlaces(casas, Decimal.ROUND_HALF_UP)
  return `${d.lt(0) ? '−' : ''}${agrupar(d, d.decimalPlaces(), SEPARADORES.BRL)}%`
}
