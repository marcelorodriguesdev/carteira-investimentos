import Decimal from 'decimal.js'

export type Currency = 'BRL' | 'USD'
type Value = Decimal | string

const SEPARATORS = { BRL: ['.', ','], USD: [',', '.'] } as const
const SYMBOL = { BRL: 'R$', USD: 'US$' } as const

/** Groups digits from the decimal text, never going through number. */
function groupDigits(value: Decimal, places: number, [thousands, decimal]: readonly [string, string]) {
  const [integer = '0', fraction] = value.abs().toFixed(places, Decimal.ROUND_HALF_UP).split('.')
  const withThousands = integer.replace(/\B(?=(\d{3})+$)/g, thousands)
  return fraction ? withThousands + decimal + fraction : withThousands
}

function negative(value: Decimal, places: number) {
  return value.toDecimalPlaces(places, Decimal.ROUND_HALF_UP).lt(0)
}

/** R$ 1.234,56 or US$ 1,234.56 */
export function formatMoney(value: Value, currency: Currency) {
  const d = new Decimal(value)
  return `${negative(d, 2) ? '−' : ''}${SYMBOL[currency]}\u00a0${groupDigits(d, 2, SEPARATORS[currency])}`
}

/** 12,5%: always pt-BR, without trailing zeros. */
export function formatPercent(value: Value, places = 2) {
  const d = new Decimal(value).toDecimalPlaces(places, Decimal.ROUND_HALF_UP)
  return `${d.lt(0) ? '−' : ''}${groupDigits(d, d.decimalPlaces(), SEPARATORS.BRL)}%`
}

/** 1.234,5: quantity in pt-BR, without trailing zeros. */
export function formatQuantity(value: Value) {
  const d = new Decimal(value)
  return groupDigits(d, d.decimalPlaces(), SEPARATORS.BRL)
}

/** Value ready to edit in a field: decimal comma, no thousands separator. */
export function toField(value: Value | null) {
  return value === null ? '' : new Decimal(value).toFixed().replace('.', ',')
}

/**
 * Reads a number typed in pt-BR and returns the API decimal text, or null if invalid.
 * Rejects what is ambiguous: in a quantity, "1.234" may mean a thousand or one point two.
 */
export function parseDecimal(typed: string, places: number): string | null {
  const text = typed.replace(/\s|R\$|US\$/g, '')
  let normalized: string
  if (/^\d+(,\d+)?$/.test(text) || /^[1-9]\d{0,2}(\.\d{3})+,\d+$/.test(text)) {
    normalized = text.replaceAll('.', '').replace(',', '.')
  } else if (/^[1-9]\d{0,2}(\.\d{3})+$/.test(text)) {
    if (places > 2 && text.split('.').length === 2) return null
    normalized = text.replaceAll('.', '')
  } else if (/^\d+\.\d+$/.test(text)) {
    normalized = text
  } else {
    return null
  }
  const d = new Decimal(normalized)
  return d.decimalPlaces() > places ? null : d.toFixed()
}

/** Like money, but without zeroing prices below a cent: US$ 0.00000812. */
export function formatPrice(value: Value, currency: Currency) {
  const d = new Decimal(value)
  if (d.gte(1) || d.lte(0)) return formatMoney(d, currency)
  const short = d.toSignificantDigits(4)
  const places = Math.max(2, short.decimalPlaces())
  return `${SYMBOL[currency]}\u00a0${groupDigits(short, places, SEPARATORS[currency])}`
}

const signOf = (d: Decimal) => (d.gt(0) ? '+' : '')

/** +R$ 10,00 or −R$ 10,00 */
export const signedMoney = (value: Value, currency: Currency) =>
  signOf(new Decimal(value).toDecimalPlaces(2, Decimal.ROUND_HALF_UP)) + formatMoney(value, currency)

/** +1,5% or −1,5% */
export const signedPercent = (value: Value, places = 2) =>
  signOf(new Decimal(value).toDecimalPlaces(places, Decimal.ROUND_HALF_UP)) + formatPercent(value, places)

/** Distance from the target in percentage points, in words. */
export function describeDeviation(deviation: Value) {
  const d = new Decimal(deviation).toDecimalPlaces(1, Decimal.ROUND_HALF_UP)
  if (d.isZero()) return 'Na meta'
  return `${formatPercent(d.abs(), 1).replace('%', '')} p.p. ${d.gt(0) ? 'acima' : 'abaixo'} da meta`
}
