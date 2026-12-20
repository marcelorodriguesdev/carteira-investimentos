import { useState } from 'react'
import Decimal from 'decimal.js'
import type { SimulatedItem, Simulation } from '../api/contributions'
import type { Category } from '../api/categories'
import { describeDifference, parseAmount, sumValues } from '../lib/contribution'
import { formatMoney, formatPercent, formatQuantity } from '../lib/format'
import { Button } from './Button'
import { Select } from './Field'
import { Card } from './Card'
import { ScoreBreakdown } from './ScoreBreakdown'
import { Dot } from './Dot'
import { ContributionReview } from './ContributionReview'
import { Sheet } from './Sheet'

interface Props {
  simulation: Simulation
  categories: Category[]
  onRecorded: () => void
}

/** Editable suggestions. Each simulation mounts this component anew. */
export function Suggestions({ simulation, categories, onRecorded }: Props) {
  const [texts, setTexts] = useState<Record<number, string>>(() =>
    Object.fromEntries(
      simulation.items
        .filter((i) => new Decimal(i.amount_brl).gt(0))
        .map((i) => [i.asset_id, formatMoney(i.amount_brl, 'BRL').replace(/^R\$\s/, '')]),
    ),
  )
  const [explained, setExplained] = useState<{ item: SimulatedItem; open: boolean } | null>(null)
  const [reviewing, setReviewing] = useState(false)

  const listed = simulation.items.filter((i) => i.asset_id in texts)
  const notListed = simulation.items.filter((i) => !(i.asset_id in texts))
  const totalSum = sumValues(Object.values(texts))
  const invalid = Object.values(texts).some((t) => parseAmount(t) === null)
  const difference = describeDifference(totalSum, simulation.amount_brl)
  const chosen = listed.flatMap((item) => {
    const value = parseAmount(texts[item.asset_id]!)
    return value && new Decimal(value).gt(0) ? [{ item, value }] : []
  })

  return (
    <>
      {simulation.warnings.map((warning) => (
        <p key={warning} role="status" className="rounded-2xl bg-fill px-4 py-3 text-caption">
          {warning}
        </p>
      ))}

      {categories.map((category) => {
        const items = listed.filter((i) => i.category_id === category.id)
        const digest = simulation.categories.find((c) => c.category_id === category.id)
        if (!items.length || !digest) return null
        return (
          <Card
            key={category.id}
            title={category.name}
            aside={
              <p className="text-right font-semibold tabular-nums">
                {formatMoney(sumValues(items.map((i) => texts[i.asset_id]!)), 'BRL')}
              </p>
            }
          >
            <p className="-mt-2 mb-1 flex items-center gap-2 text-caption text-secondary tabular-nums">
              <Dot color={category.color} />
              {formatPercent(digest.current_percent, 1)} da carteira hoje, meta {formatPercent(digest.target)}
            </p>
            <ul className="divide-y divide-separator">
              {items.map((item) => (
                <SuggestionRow
                  key={item.asset_id}
                  item={item}
                  text={texts[item.asset_id]!}
                  onChange={(t) => setTexts({ ...texts, [item.asset_id]: t })}
                  onExplain={() => setExplained({ item, open: true })}
                />
              ))}
            </ul>
          </Card>
        )
      })}

      <Card>
        {notListed.length > 0 && (
          <div className="mb-4">
            <Select
              label="Incluir outro ativo"
              value=""
              onChange={(e) => e.target.value && setTexts({ ...texts, [Number(e.target.value)]: '' })}
            >
              <option value="">Escolher…</option>
              {notListed.map((i) => (
                <option key={i.asset_id} value={i.asset_id}>
                  {i.name}
                </option>
              ))}
            </Select>
          </div>
        )}
        <div role="status" className="flex items-baseline justify-between gap-3 tabular-nums">
          <span>
            Soma
            <span className="block text-caption text-secondary">
              de {formatMoney(simulation.amount_brl, 'BRL')} do aporte
            </span>
          </span>
          <span className="text-right">
            <span className="text-title">{formatMoney(totalSum, 'BRL')}</span>
            {difference && <span className="block text-caption font-medium">{difference}</span>}
          </span>
        </div>
        <Button
          className="mt-4 w-full"
          disabled={invalid || chosen.length === 0}
          onClick={() => setReviewing(true)}
        >
          Revisar aporte
        </Button>
      </Card>

      <Sheet
        title={explained?.item.name ?? ''}
        open={explained?.open ?? false}
        onClose={() => setExplained((e) => e && { ...e, open: false })}
      >
        {explained && <ScoreBreakdown item={explained.item} />}
      </Sheet>
      <ContributionReview
        open={reviewing}
        chosen={chosen}
        contribution={simulation.amount_brl}
        fx_rate={simulation.fx_rate.value}
        onBack={() => setReviewing(false)}
        onRecorded={onRecorded}
      />
    </>
  )
}

interface RowProps {
  item: SimulatedItem
  text: string
  onChange: (text: string) => void
  onExplain: () => void
}

function SuggestionRow({ item, text, onChange, onExplain }: RowProps) {
  const value = parseAmount(text)
  const untouched = value !== null && new Decimal(value).eq(item.amount_brl) && !new Decimal(value).isZero()
  const badge = item.incomplete_data
    ? 'Dados incompletos'
    : item.no_fundamentals && item.components.some((c) => c.key === 'em_baixa')
      ? 'Sem fundamentos disponíveis'
      : null
  const purchase = [
    item.quantity !== null && `${formatQuantity(item.quantity)} ${item.whole_shares ? 'cotas' : 'un.'}`,
    item.currency === 'USD' && formatMoney(item.native_amount, 'USD'),
  ].filter(Boolean)
  return (
    <li className="grid grid-cols-[1fr_9rem] gap-x-3 py-3">
      <div className="min-w-0">
        <p className="font-medium break-words">{item.name}</p>
        {item.ticker && <p className="text-caption text-secondary">{item.ticker}</p>}
      </div>
      <div>
        <div className="relative">
          <span aria-hidden className="absolute inset-y-0 left-3 flex items-center text-secondary">
            R$
          </span>
          <input
            type="text"
            inputMode="decimal"
            autoComplete="off"
            aria-label={`Valor para ${item.name}, em reais`}
            aria-invalid={value === null || undefined}
            className="field pl-10! text-right tabular-nums"
            value={text}
            onChange={(e) => onChange(e.target.value)}
          />
        </div>
        <p className="mt-1 min-h-[1.4em] text-right text-caption text-secondary tabular-nums">
          {value === null ? <span className="text-danger">Valor inválido</span> : untouched && purchase.map((c) => <span key={String(c)} className="block">{c}</span>)}
        </p>
      </div>
      <div className="col-span-2 text-caption text-secondary">
        <p>{item.reason}</p>
        {badge && <p className="mt-0.5 font-medium text-foreground">{badge}</p>}
        {item.score !== null && (
          <button type="button" onClick={onExplain} className="min-h-11 font-medium text-accent">
            Score {new Decimal(item.score).toFixed(0)}: ver como foi calculado
            <span className="sr-only"> para {item.name}</span>
          </button>
        )}
      </div>
    </li>
  )
}
