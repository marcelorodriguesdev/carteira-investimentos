import Decimal from 'decimal.js'
import { useState } from 'react'
import { type SimulatedItem, useConfirmContribution, useReview } from '../api/contributions'
import { createKeyring } from '../lib/contribution'
import { formatMoney, formatPrice, formatQuantity, parseDecimal, toField } from '../lib/format'
import { Button } from './Button'
import { Field } from './Field'
import { QueryState, ErrorMessage } from './QueryState'
import { Sheet } from './Sheet'

interface Props {
  open: boolean
  chosen: { item: SimulatedItem; value: string }[]
  contribution: string
  fx_rate: string
  onBack: () => void
  onRecorded: () => void
}

export function ContributionReview({ open, chosen, contribution, fx_rate, onBack, onRecorded }: Props) {
  const [fxRateText, setFxRateText] = useState(() => toField(fx_rate))
  const [keyring] = useState(() => createKeyring())
  const parsed = parseDecimal(fxRateText, 8)
  const parsedFxRate = parsed !== null && new Decimal(parsed).gt(0) && new Decimal(parsed).lte(1000) ? parsed : null
  const review = useReview(
    chosen.map(({ item, value }) => ({ asset_id: item.asset_id, amount_brl: value })),
    parsedFxRate,
    open,
  )
  const confirm = useConfirmContribution()
  const data = review.data
  const upToDate = data !== undefined && !review.isFetching && !review.error && parsedFxRate !== null
  const leftover = data && new Decimal(contribution).minus(data.total_brl)

  function record() {
    if (!upToDate) return
    const content = {
      fx_rate: data.fx_rate,
      items: data.items.map((i) => {
        const { item } = chosen.find((e) => e.item.asset_id === i.asset_id)!
        const suggestedValue = new Decimal(item.amount_brl).gt(0)
        return {
          asset_id: i.asset_id,
          amount_brl: i.entered_amount,
          price: i.price,
          score: item.score,
          reason: suggestedValue ? item.reason : 'Incluído por você',
        }
      }),
    }
    confirm.mutate(
      { key: keyring.keyFor(content), ...content },
      {
        onSuccess: () => {
          keyring.forget()
          onRecorded()
        },
      },
    )
  }

  return (
    <Sheet title="Você está prestes a registrar este aporte" open={open} onClose={onBack}>
      <div className="grid gap-4">
        {chosen.some(({ item }) => item.currency === 'USD') && (
          <Field
            label="Câmbio pago, em reais por dólar"
            inputMode="decimal"
            value={fxRateText}
            error={parsedFxRate === null ? 'Valor inválido. Exemplo: 5,65' : null}
            hint="Se a corretora cobrou spread ou IOF, informe o câmbio final."
            onChange={(e) => setFxRateText(e.target.value)}
          />
        )}
        {data ? (
          <div className={review.isFetching ? 'opacity-60' : ''}>
            <ul className="divide-y divide-separator">
              {data.items.map((i) => (
                <li key={i.asset_id} className="flex justify-between gap-4 py-3">
                  <span className="min-w-0">
                    <span className="block break-words">{i.name}</span>
                    <span className="block text-caption text-secondary tabular-nums">
                      {i.quantity !== null && i.price !== null
                        ? `${formatQuantity(i.quantity)} × ${formatPrice(i.price, i.currency)}`
                        : 'Soma ao valor atual'}
                    </span>
                  </span>
                  <span className="shrink-0 text-right font-medium tabular-nums">
                    {formatMoney(i.amount_brl, 'BRL')}
                    {i.currency === 'USD' && (
                      <span className="block text-caption font-normal text-secondary">
                        {formatMoney(i.native_amount, 'USD')}
                      </span>
                    )}
                  </span>
                </li>
              ))}
            </ul>
            <p className="flex justify-between gap-4 border-t border-separator pt-3 font-semibold tabular-nums">
              <span>Total registrado</span>
              <span>{formatMoney(data.total_brl, 'BRL')}</span>
            </p>
            {leftover && !leftover.isZero() && (
              <p className="mt-1 text-caption text-secondary">
                {leftover.gt(0)
                  ? `${formatMoney(leftover, 'BRL')} do aporte ficam de fora.`
                  : `São ${formatMoney(leftover.abs(), 'BRL')} a mais do que você informou.`}
              </p>
            )}
            {data.warnings.map((a) => (
              <p key={a} className="mt-2 rounded-xl bg-fill px-3 py-2 text-caption">
                {a}
              </p>
            ))}
          </div>
        ) : (
          parsedFxRate !== null && <QueryState error={review.error} retry={review.refetch} />
        )}
        {data && <ErrorMessage error={review.error} />}
        <p className="text-caption text-secondary">
          Isto só atualiza a carteira no app. A compra é feita por você, na corretora.
        </p>
        <ErrorMessage error={confirm.error} />
        <div className="grid grid-cols-2 gap-3">
          <Button variant="secondary" onClick={onBack}>
            Voltar
          </Button>
          <Button disabled={!upToDate || !data.items.length || confirm.isPending} onClick={record}>
            {confirm.isPending ? 'Registrando…' : 'Confirmar'}
          </Button>
        </div>
      </div>
    </Sheet>
  )
}
