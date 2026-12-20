import { type Contribution, useContributions, useUndoContribution } from '../api/contributions'
import { formatMoney, formatPrice, formatQuantity } from '../lib/format'
import { RemoveButton } from './RemoveButton'
import { Card } from './Card'
import { QueryState } from './QueryState'

const dateFormat = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'medium' })
const timeFormat = new Intl.DateTimeFormat('pt-BR', { timeStyle: 'short' })

export function ContributionHistory({ onUndo }: { onUndo: () => void }) {
  const contributions = useContributions()
  const undo = useUndoContribution()
  const last = contributions.data?.find((a) => a.can_undo)
  return (
    <Card title="Histórico de aportes">
      {!contributions.data ? (
        <QueryState error={contributions.error} retry={contributions.refetch} />
      ) : contributions.data.length === 0 ? (
        <p className="text-secondary">Os aportes que você confirmar aparecem aqui.</p>
      ) : (
        <>
          <ul className="divide-y divide-separator">
            {contributions.data.map((a) => (
              <li key={a.id}>
                <Row contribution={a} />
              </li>
            ))}
          </ul>
          {last && (
            <RemoveButton
              key={last.id}
              label="Desfazer último aporte"
              stock="Desfazer"
              warning={`O aporte de ${formatMoney(last.total_brl, 'BRL')}, de ${dateFormat.format(new Date(last.data))}, sai da carteira. Ele continua no histórico como desfeito.`}
              pending={undo.isPending}
              error={undo.error}
              onConfirm={() => undo.mutate(last.id, { onSuccess: onUndo })}
            />
          )}
        </>
      )}
    </Card>
  )
}

function Row({ contribution }: { contribution: Contribution }) {
  const undone = contribution.status === 'undone'
  return (
    <details>
      <summary className="flex min-h-14 cursor-pointer items-center justify-between gap-3">
        <span>
          {dateFormat.format(new Date(contribution.data))}
          <span className="block text-caption text-secondary">
            {timeFormat.format(new Date(contribution.data))} ·{' '}
            {undone ? 'Desfeito' : contribution.items.length === 1 ? '1 ativo' : `${contribution.items.length} ativos`}
          </span>
        </span>
        <span className={`font-medium tabular-nums ${undone ? 'text-secondary line-through' : ''}`}>
          {formatMoney(contribution.total_brl, 'BRL')}
        </span>
      </summary>
      <ul className="grid gap-3 pb-4 text-caption">
        {contribution.items.map((i) => (
          <li key={i.asset_id}>
            <span className="flex justify-between gap-4 font-medium tabular-nums">
              <span>{i.name}</span>
              {formatMoney(i.amount_brl, 'BRL')}
            </span>
            {i.quantity !== null && i.price !== null && (
              <span className="block text-secondary tabular-nums">
                {formatQuantity(i.quantity)} × {formatPrice(i.price, i.currency)}
              </span>
            )}
            <span className="block text-secondary">{i.reason}</span>
          </li>
        ))}
        <li className="text-secondary tabular-nums">Dólar a {formatMoney(contribution.fx_rate_used, 'BRL')}</li>
      </ul>
    </details>
  )
}
