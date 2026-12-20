import Decimal from 'decimal.js'
import { type FormEvent, useState } from 'react'
import { type Asset, useUpdateValue, useUndoValue, useValues, type ManualValue } from '../api/assets'
import { formatMoney, parseDecimal } from '../lib/format'
import { Button } from './Button'
import { Field } from './Field'
import { QueryState, ErrorMessage } from './QueryState'
import { Segmented } from './Segmented'

const REASONS = [
  { value: 'gain', text: 'Rendimento' },
  { value: 'flow', text: 'Aporte ou resgate' },
] as const

const SOURCE_NAME: Record<ManualValue['source'], string> = {
  registration: 'Cadastro',
  gain: 'Rendimento',
  contribution: 'Aporte',
  withdrawal: 'Resgate',
}

const dateFormat = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'medium', timeStyle: 'short' })

interface Props {
  asset: Asset
  onDone: () => void
  onEdit: () => void
}

/** Quick update of a manual asset value. */
export function ValueForm({ asset, onDone, onEdit }: Props) {
  const [text, setText] = useState('')
  const [reason, setReason] = useState<(typeof REASONS)[number]['value']>('gain')
  const [invalid, setInvalid] = useState(false)
  const refresh = useUpdateValue(asset.id)
  const undo = useUndoValue(asset.id)
  const values = useValues(asset.id)

  const current = asset.manual_value!
  const newValue = parseDecimal(text, 2)
  const difference = newValue === null ? null : new Decimal(newValue).minus(current)

  function submit(event: FormEvent) {
    event.preventDefault()
    setInvalid(newValue === null)
    if (newValue === null) return
    refresh.mutate({ value: newValue, is_flow: reason === 'flow' }, { onSuccess: onDone })
  }

  return (
    <div className="grid gap-6">
      <form onSubmit={submit} noValidate className="grid gap-4">
        <div>
          <p className="text-caption text-secondary">Valor atual</p>
          <p className="text-large-title tabular-nums">{formatMoney(current, asset.currency)}</p>
        </div>
        <Field
          label="Novo valor total"
          inputMode="decimal"
          data-foco
          value={text}
          error={invalid ? 'Valor inválido. Exemplo: 1234,56' : null}
          hint={
            difference
              ? `Diferença: ${difference.gt(0) ? '+' : ''}${formatMoney(difference, asset.currency)}`
              : 'Digite o total que aparece no banco, não só a diferença.'
          }
          onChange={(e) => {
            setInvalid(false)
            setText(e.target.value)
          }}
        />
        <Segmented label="Motivo da diferença" options={REASONS} value={reason} onChange={setReason} />
        <ErrorMessage error={refresh.error} />
        <Button type="submit" disabled={refresh.isPending || undo.isPending}>
          Atualizar valor
        </Button>
      </form>

      <section>
        <h3 className="mb-1 font-semibold">Histórico</h3>
        {values.data ? (
          <ul className="divide-y divide-separator">
            {values.data.map((v) => (
              <li key={v.id} className="flex min-h-14 items-center justify-between gap-3">
                <span>
                  {SOURCE_NAME[v.source]}
                  <span className="block text-caption text-secondary">{dateFormat.format(new Date(v.data))}</span>
                </span>
                <span className="tabular-nums">{formatMoney(v.value, asset.currency)}</span>
              </li>
            ))}
          </ul>
        ) : (
          <QueryState error={values.error} retry={values.refetch} />
        )}
        <ErrorMessage error={undo.error} />
        {values.data && values.data.length > 1 && (
          <button
            type="button"
            disabled={undo.isPending || values.isFetching}
            onClick={() => undo.mutate(values.data[0]!.id)}
            className="min-h-11 font-medium text-accent disabled:opacity-40"
          >
            Desfazer última atualização
          </button>
        )}
      </section>

      <Button variant="secondary" onClick={onEdit}>
        Editar dados do ativo
      </Button>
    </div>
  )
}
