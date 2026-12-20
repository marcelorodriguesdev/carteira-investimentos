import { createContext, type ReactNode, useContext, useState } from 'react'
import type { Value } from '../api/portfolio'
import { formatMoney, type Currency } from './format'

const Context = createContext<{ currency: Currency; change: (currency: Currency) => void } | null>(null)

/** Currency of totals and charts, remembered between visits. */
export function CurrencyProvider({ children }: { children: ReactNode }) {
  const [currency, setCurrency] = useState<Currency>(() => {
    try {
      return localStorage.getItem('currency') === 'USD' ? 'USD' : 'BRL'
    } catch {
      return 'BRL'
    }
  })
  function change(newCurrency: Currency) {
    try {
      localStorage.setItem('currency', newCurrency)
    } catch {
      // Without storage, the choice lasts until reload.
    }
    setCurrency(newCurrency)
  }
  return <Context value={{ currency, change }}>{children}</Context>
}

export function useCurrency() {
  const context = useContext(Context)
  if (!context) throw new Error('useMoeda precisa do ProvedorMoeda')
  return context
}

export const other = (currency: Currency): Currency => (currency === 'BRL' ? 'USD' : 'BRL')

export function showValue(value: Value, currency: Currency) {
  const numberText = currency === 'BRL' ? value.brl : value.usd
  return numberText === null ? '—' : formatMoney(numberText, currency)
}
