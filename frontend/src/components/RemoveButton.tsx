import { useState } from 'react'
import { Button } from './Button'
import { ErrorMessage } from './QueryState'

interface Props {
  label: string
  warning: string
  /** Text of the confirming button. */
  stock?: string
  pending: boolean
  error: Error | null
  onConfirm: () => void
}

/** Asks for confirmation in place, without opening another window. */
export function RemoveButton({ label, warning, stock = 'Remover', pending, error, onConfirm }: Props) {
  const [confirming, setConfirming] = useState(false)
  if (!confirming) {
    return (
      <button type="button" onClick={() => setConfirming(true)} className="min-h-11 w-full font-medium text-danger">
        {label}
      </button>
    )
  }
  return (
    <div role="group" aria-label={label} className="grid gap-3 rounded-2xl bg-background p-4">
      <p className="text-caption">{warning}</p>
      <ErrorMessage error={error} />
      <div className="grid grid-cols-2 gap-3">
        <Button variant="secondary" autoFocus onClick={() => setConfirming(false)}>
          Cancelar
        </Button>
        <Button variant="secondary" className="text-danger!" disabled={pending} onClick={onConfirm}>
          {stock}
        </Button>
      </div>
    </div>
  )
}
