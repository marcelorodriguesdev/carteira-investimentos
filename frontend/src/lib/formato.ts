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

/** 1.234,5: quantidade em pt-BR, sem zeros à direita. */
export function formatarQuantidade(valor: Valor) {
  const d = new Decimal(valor)
  return agrupar(d, d.decimalPlaces(), SEPARADORES.BRL)
}

/** Valor pronto para editar em um campo: vírgula decimal, sem milhar. */
export function paraCampo(valor: Valor | null) {
  return valor === null ? '' : new Decimal(valor).toFixed().replace('.', ',')
}

/**
 * Lê um número digitado em pt-BR e devolve o texto decimal da API, ou null se inválido.
 * Recusa o que é ambíguo: em quantidade, "1.234" pode ser mil ou um vírgula dois.
 */
export function lerDecimal(digitado: string, casas: number): string | null {
  const texto = digitado.replace(/\s|R\$|US\$/g, '')
  let normal: string
  if (/^\d+(,\d+)?$/.test(texto) || /^[1-9]\d{0,2}(\.\d{3})+,\d+$/.test(texto)) {
    normal = texto.replaceAll('.', '').replace(',', '.')
  } else if (/^[1-9]\d{0,2}(\.\d{3})+$/.test(texto)) {
    if (casas > 2 && texto.split('.').length === 2) return null
    normal = texto.replaceAll('.', '')
  } else if (/^\d+\.\d+$/.test(texto)) {
    normal = texto
  } else {
    return null
  }
  const d = new Decimal(normal)
  return d.decimalPlaces() > casas ? null : d.toFixed()
}

/** Como dinheiro, mas sem zerar preços de frações de centavo: US$ 0.00000812. */
export function formatarPreco(valor: Valor, moeda: Moeda) {
  const d = new Decimal(valor)
  if (d.gte(1) || d.lte(0)) return formatarDinheiro(d, moeda)
  const curto = d.toSignificantDigits(4)
  const casas = Math.max(2, curto.decimalPlaces())
  return `${SIMBOLO[moeda]}\u00a0${agrupar(curto, casas, SEPARADORES[moeda])}`
}

const sinalDe = (d: Decimal) => (d.gt(0) ? '+' : '')

/** +R$ 10,00 ou −R$ 10,00 */
export const dinheiroComSinal = (valor: Valor, moeda: Moeda) =>
  sinalDe(new Decimal(valor).toDecimalPlaces(2, Decimal.ROUND_HALF_UP)) + formatarDinheiro(valor, moeda)

/** +1,5% ou −1,5% */
export const percentualComSinal = (valor: Valor, casas = 2) =>
  sinalDe(new Decimal(valor).toDecimalPlaces(casas, Decimal.ROUND_HALF_UP)) + formatarPercentual(valor, casas)

/** Distância da meta em pontos percentuais, em palavras. */
export function descreverDesvio(desvio: Valor) {
  const d = new Decimal(desvio).toDecimalPlaces(1, Decimal.ROUND_HALF_UP)
  if (d.isZero()) return 'Na meta'
  return `${formatarPercentual(d.abs(), 1).replace('%', '')} p.p. ${d.gt(0) ? 'acima' : 'abaixo'} da meta`
}
