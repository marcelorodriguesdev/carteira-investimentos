import { type FormEvent, useState } from 'react'
import {
  type Asset,
  type PricingMode,
  type Subtype,
  useCreateAsset,
  useUpdateAsset,
  useRemoveAsset,
} from '../api/assets'
import { useTickerLookup } from '../api/portfolio'
import type { Category, CategorySlug } from '../api/categories'
import { formatPrice, parseDecimal, toField } from '../lib/format'
import { Button } from './Button'
import { RemoveButton } from './RemoveButton'
import { Field, Select } from './Field'
import { ErrorMessage } from './QueryState'
import { Segmented } from './Segmented'
import { TagPicker } from './TagPicker'

const SUBTYPES: Record<CategorySlug, Subtype[]> = {
  stocks: ['stock', 'etf'],
  'br-fixed-income': ['fixed_income'],
  crypto: ['crypto'],
  'br-stocks': ['stock', 'fii', 'etf'],
}
const SUBTYPE_NAME: Record<Subtype, string> = {
  stock: 'Ação',
  etf: 'ETF',
  fii: 'FII',
  crypto: 'Cripto',
  fixed_income: 'Renda fixa',
}
const TICKER_EXAMPLE: Record<CategorySlug, string> = {
  stocks: 'Ex.: VOO, AAPL',
  'br-fixed-income': '',
  crypto: 'Ex.: BTC, ETH',
  'br-stocks': 'Ex.: PETR4, HGLG11',
}
const MODES: { value: PricingMode; text: string }[] = [
  { value: 'market', text: 'Cotação' },
  { value: 'manual', text: 'Valor manual' },
]
const VALUE_ERROR = 'Valor inválido. Exemplo: 1234,56'
const QUANTITY_ERROR = 'Número inválido. Use vírgula nas casas decimais, como 1,234'

interface Props {
  categories: Category[]
  initialCategory?: number
  asset?: Asset
  onDone: () => void
}

/** Today in the local timezone, as the date field expects. */
const today = () => new Date().toLocaleDateString('sv-SE')

export function AssetForm({ categories, initialCategory, asset, onDone }: Props) {
  const [fields, setFields] = useState({
    categoryId: asset?.category_id ?? initialCategory ?? categories[0]!.id,
    name: asset?.name ?? '',
    ticker: asset?.ticker ?? '',
    subtype: asset?.subtype ?? ('stock' as Subtype),
    mode: asset?.pricing_mode ?? ('market' as PricingMode),
    quantity: asset ? toField(asset.quantity) : '',
    manualPrice: toField(asset?.manual_price ?? null),
    currentValue: '',
    rating: asset?.rating ? String(Number(asset.rating)) : '',
    watch: asset?.on_watchlist ?? false,
    investedAmount: toField(asset?.invested_amount ?? null),
    appliedAt: asset?.applied_at ?? '',
    maturity: asset?.maturity ?? '',
    rate_index: asset?.rate_index ?? '',
    tags: asset?.tags ?? [],
  })
  const [errors, setErrors] = useState<Record<string, string>>({})
  const lookup = useTickerLookup()
  const create = useCreateAsset()
  const update = useUpdateAsset(asset?.id ?? 0)
  const remove = useRemoveAsset(asset?.id ?? 0)
  const pending = create.isPending || update.isPending || remove.isPending

  const category = categories.find((c) => c.id === fields.categoryId)!
  const fixedIncome = category.slug === 'br-fixed-income'
  const mode: PricingMode = fixedIncome ? 'manual' : fields.mode
  const subtypes = SUBTYPES[category.slug]
  const subtype = subtypes.includes(fields.subtype) ? fields.subtype : subtypes[0]!
  // Changing the currency would change the meaning of the saved amounts.
  const allowedCategories = asset
    ? categories.filter((c) => c.base_currency === asset.currency && (mode === 'manual' || c.slug !== 'br-fixed-income'))
    : categories

  function change(updated: Partial<typeof fields>) {
    setFields((currentValues) => ({ ...currentValues, ...updated }))
  }

  function checkTicker() {
    const ticker = fields.ticker.trim()
    if (!ticker || ticker === asset?.ticker) return
    lookup.mutate(
      { ticker, categoryId: fields.categoryId },
      {
        onSuccess: (data) =>
          setFields((currentValues) => ({
            ...currentValues,
            name: currentValues.name || (data.name ?? ''),
            subtype: data.kind === 'ETF' ? 'etf' : currentValues.subtype,
          })),
      },
    )
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    const newErrors: Record<string, string> = {}
    const ler = (field: 'quantity' | 'manualPrice' | 'currentValue' | 'investedAmount', places: number, error: string) => {
      const value = parseDecimal(fields[field], places)
      if (value === null) newErrors[field] = error
      return value
    }

    if (!fields.name.trim()) newErrors.name = 'Dê um nome ao ativo'
    if (mode === 'market' && !fields.ticker.trim()) newErrors.ticker = 'Informe o ticker'
    const withPosition = !fields.watch
    const quantity = mode === 'market' && withPosition ? ler('quantity', 12, QUANTITY_ERROR) : '0'
    const manualPrice = mode === 'market' && fields.manualPrice.trim() ? ler('manualPrice', 10, QUANTITY_ERROR) : null
    const currentValue = mode === 'manual' && !asset ? (withPosition ? ler('currentValue', 2, VALUE_ERROR) : '0') : null
    const investedAmount = fields.investedAmount.trim() ? ler('investedAmount', 2, VALUE_ERROR) : null
    setErrors(newErrors)
    if (Object.keys(newErrors).length) return

    const data = {
      category_id: category.id,
      name: fields.name.trim(),
      ticker: mode === 'market' ? fields.ticker.trim() : null,
      subtype,
      quantity: quantity!,
      manual_price: manualPrice,
      rating: fields.rating || null,
      on_watchlist: fields.watch,
      invested_amount: investedAmount,
      applied_at: fields.appliedAt || null,
      maturity: (fixedIncome && fields.maturity.trim()) || null,
      rate_index: (fixedIncome && fields.rate_index.trim()) || null,
      tag_ids: fields.tags.map((t) => t.id),
    }
    if (asset) update.mutate(data, { onSuccess: onDone })
    else create.mutate({ ...data, pricing_mode: mode, manual_value: currentValue }, { onSuccess: onDone })
  }

  const symbol = category.base_currency === 'USD' ? 'US$' : 'R$'
  // Once a value is recorded, only the value sheet can zero a manual asset.
  const canWatch = !(asset?.pricing_mode === 'manual' && Number(asset.manual_value) > 0)

  return (
    <form onSubmit={submit} noValidate className="grid gap-5">
      <Select
        label="Categoria"
        value={fields.categoryId}
        onChange={(e) => {
          lookup.reset()
          change({ categoryId: Number(e.target.value) })
        }}
      >
        {allowedCategories.map((c) => (
          <option key={c.id} value={c.id}>
            {c.name}
          </option>
        ))}
      </Select>

      {!fixedIncome && !asset && (
        <Segmented label="Como acompanhar o preço" options={MODES} value={mode} onChange={(m) => change({ mode: m })} />
      )}

      {subtypes.length > 1 && (
        <Segmented
          label="Tipo"
          options={subtypes.map((s) => ({ value: s, text: SUBTYPE_NAME[s] }))}
          value={subtype}
          onChange={(s) => change({ subtype: s })}
        />
      )}

      {mode === 'market' && (
        <Field
          label="Ticker"
          placeholder={TICKER_EXAMPLE[category.slug]}
          autoCapitalize="characters"
          autoCorrect="off"
          spellCheck={false}
          maxLength={24}
          value={fields.ticker}
          error={errors.ticker ?? lookup.error?.message}
          hint={
            lookup.isPending
              ? 'Conferindo no Yahoo…'
              : lookup.data &&
                `✓ ${lookup.data.name ?? lookup.data.ticker}, ${formatPrice(lookup.data.price, lookup.data.currency)}`
          }
          onBlur={checkTicker}
          onChange={(e) => {
            lookup.reset()
            change({ ticker: e.target.value })
          }}
        />
      )}

      <Field
        label="Nome"
        placeholder={fixedIncome ? 'Ex.: Tesouro Selic 2031' : undefined}
        maxLength={120}
        value={fields.name}
        error={errors.name}
        onChange={(e) => change({ name: e.target.value })}
      />

      {canWatch && (
        <label className="flex min-h-11 items-center gap-3">
          <input
            type="checkbox"
            className="size-5 accent-button"
            checked={fields.watch}
            onChange={(e) => change({ watch: e.target.checked })}
          />
          Ainda não tenho, só quero acompanhar
        </label>
      )}

      {!fields.watch && mode === 'market' && (
        <Field
          label="Quantidade"
          inputMode="decimal"
          value={fields.quantity}
          error={errors.quantity}
          onChange={(e) => change({ quantity: e.target.value })}
        />
      )}
      {mode === 'market' && (asset || lookup.isError || create.isError || fields.manualPrice) && (
        <Field
          label={`Preço manual (${symbol}), opcional`}
          hint="Enquanto estiver preenchido, vale no lugar da cotação do Yahoo."
          inputMode="decimal"
          value={fields.manualPrice}
          error={errors.manualPrice}
          onChange={(e) => change({ manualPrice: e.target.value })}
        />
      )}
      {!fields.watch && mode === 'manual' && !asset && (
        <Field
          label={`Valor atual (${symbol})`}
          inputMode="decimal"
          value={fields.currentValue}
          error={errors.currentValue}
          onChange={(e) => change({ currentValue: e.target.value })}
        />
      )}

      <TagPicker selected={fields.tags} onChange={(tags) => change({ tags })} />

      <Select
        label="Minha nota"
        hint="Com nota 0, o ativo não recebe sugestão de aporte."
        value={fields.rating}
        onChange={(e) => change({ rating: e.target.value })}
      >
        <option value="">Sem nota</option>
        {Array.from({ length: 11 }, (_, n) => (
          <option key={n} value={n}>
            {n}
          </option>
        ))}
      </Select>

      {fixedIncome && (
        <div className="grid grid-cols-2 gap-3">
          <Field
            label="Indexador"
            placeholder="Ex.: 110% CDI"
            maxLength={60}
            value={fields.rate_index}
            onChange={(e) => change({ rate_index: e.target.value })}
          />
          <Field
            label="Vencimento"
            placeholder="Ex.: jul/2027"
            maxLength={60}
            value={fields.maturity}
            onChange={(e) => change({ maturity: e.target.value })}
          />
        </div>
      )}

      <div className="grid grid-cols-2 gap-3">
        <Field
          label={`Valor aplicado (${symbol}), opcional`}
          inputMode="decimal"
          value={fields.investedAmount}
          error={errors.investedAmount}
          onChange={(e) => change({ investedAmount: e.target.value })}
        />
        <Field
          label="Data da aplicação, opcional"
          type="date"
          max={today()}
          value={fields.appliedAt}
          onChange={(e) => change({ appliedAt: e.target.value })}
        />
      </div>
      {mode === 'manual' && (
        <p className="-mt-2 text-caption text-secondary">
          Com o valor e a data, o app mostra quanto a aplicação rendeu, inclusive ao ano. Sem eles, conta a partir do
          cadastro.
        </p>
      )}

      <ErrorMessage error={create.error ?? update.error} />
      <Button type="submit" disabled={pending}>
        {asset ? 'Salvar' : 'Adicionar'}
      </Button>
      {asset && (
        <RemoveButton
          label="Remover ativo"
          warning={`${asset.name} sairá da carteira. Não dá para desfazer pelo app.`}
          pending={pending}
          error={remove.error}
          onConfirm={() => remove.mutate(undefined, { onSuccess: onDone })}
        />
      )}
    </form>
  )
}
