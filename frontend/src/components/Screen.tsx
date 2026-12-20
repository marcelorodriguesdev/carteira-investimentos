import type { ReactNode } from 'react'
import { Link } from 'react-router'
import type { Currency } from '../lib/format'
import { useCurrency } from '../lib/currency'
import { Icon } from './Icon'
import { Segmented } from './Segmented'

const CURRENCIES: { value: Currency; text: string }[] = [
  { value: 'BRL', text: 'R$' },
  { value: 'USD', text: 'US$' },
]

function CurrencyPicker() {
  const { currency, change } = useCurrency()
  return <Segmented label="Moeda dos totais" options={CURRENCIES} value={currency} onChange={change} />
}

interface Props {
  title: string
  /** Shows the R$/US$ picker, on screens with totals. */
  withCurrency?: boolean
  /** Uses more of the width on large screens, for dashboards in columns. */
  wide?: boolean
  children: ReactNode
}

/** Common frame: large title, currency and shortcut to settings. */
export function Screen({ title, withCurrency, wide, children }: Props) {
  return (
    <main className={`mx-auto max-w-3xl px-4 ${wide ? 'xl:max-w-6xl' : ''} pt-[max(1.25rem,env(safe-area-inset-top))] pb-[calc(6rem+env(safe-area-inset-bottom))] md:px-8 md:pt-8 md:pb-12`}>
      <header className="mb-5 flex items-center gap-2.5">
        <h1 className={`min-w-0 flex-1 text-large-title ${withCurrency ? 'max-md:text-[1.75rem]' : ''}`}>{title}</h1>
        {withCurrency && <CurrencyPicker />}
        <Link
          to="/settings"
          aria-label="Ajustes"
          className="grid size-11 shrink-0 place-items-center rounded-full bg-fill text-accent"
        >
          <Icon name="settings" />
        </Link>
      </header>
      <div className="grid gap-4">{children}</div>
    </main>
  )
}
