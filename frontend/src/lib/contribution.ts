import Decimal from 'decimal.js'
import { formatMoney, parseDecimal } from './format'

/** An empty field counts as zero; null when the text is not an amount. */
export const parseAmount = (text: string) => (text.trim() === '' ? '0' : parseDecimal(text, 2))

export function sumValues(texts: string[]) {
  return texts.reduce((totalSum, t) => totalSum.plus(parseAmount(t) ?? 0), new Decimal(0))
}

/** Compares the sum of the rows with the contribution amount. */
export function describeDifference(totalSum: Decimal, contribution: string) {
  const difference = new Decimal(contribution).minus(totalSum)
  if (difference.isZero()) return null
  const value = formatMoney(difference.abs(), 'BRL')
  return difference.gt(0) ? `${value} sem destino` : `${value} acima do aporte`
}

/**
 * Key that keeps the same contribution from being recorded twice: resending uses the same key;
 * changing anything generates another one.
 */
export function createKeyring(generate: () => string = () => crypto.randomUUID()) {
  let last: { content: string; key: string } | null = null
  return {
    keyFor(data: unknown) {
      const content = JSON.stringify(data)
      if (last?.content !== content) last = { content, key: generate() }
      return last.key
    },
    /** Once saved, an identical contribution is a new contribution. */
    forget() {
      last = null
    },
  }
}
