import Decimal from 'decimal.js'
import { type FormEvent, useState } from 'react'
import { useSimulate } from '../api/contributions'
import { useCategories } from '../api/categories'
import { Button } from '../components/Button'
import { Field } from '../components/Field'
import { Card } from '../components/Card'
import { ErrorMessage } from '../components/QueryState'
import { ContributionHistory } from '../components/ContributionHistory'
import { Suggestions } from '../components/Suggestions'
import { Screen } from '../components/Screen'
import { parseDecimal } from '../lib/format'

export function Contribution() {
  const categories = useCategories()
  const simulate = useSimulate()
  const [text, setText] = useState('')
  const [invalid, setInvalid] = useState(false)
  const [recorded, setRecorded] = useState(false)

  function submit(event: FormEvent) {
    event.preventDefault()
    const value = parseDecimal(text, 2)
    const valid = value !== null && new Decimal(value).gt(0)
    setInvalid(!valid)
    setRecorded(false)
    if (valid) simulate.mutate(value)
  }

  return (
    <Screen title="Aporte">
      <Card>
        <form onSubmit={submit} noValidate className="grid gap-4">
          <Field
            label="Quanto você vai aportar, em reais?"
            inputMode="decimal"
            placeholder="1.000,00"
            value={text}
            error={invalid ? 'Informe um valor maior que zero. Exemplo: 1.000,00' : null}
            onChange={(e) => {
              setInvalid(false)
              setText(e.target.value)
            }}
          />
          <ErrorMessage error={simulate.error ?? categories.error} />
          <Button type="submit" disabled={simulate.isPending}>
            {simulate.isPending ? 'Analisando seus ativos…' : 'Simular'}
          </Button>
        </form>
        <p className="mt-4 text-caption text-secondary">
          Sugestão baseada em regras e dados públicos, não é recomendação de investimento.
        </p>
      </Card>

      <div role="status" className={recorded ? '' : 'hidden'}>
        {recorded && (
          <p className="rounded-2xl bg-fill px-4 py-3 font-medium">Aporte registrado. Sua carteira já está atualizada.</p>
        )}
      </div>

      {simulate.data && categories.data && (
        <Suggestions
          key={simulate.submittedAt}
          simulation={simulate.data}
          categories={categories.data}
          onRecorded={() => {
            simulate.reset()
            setText('')
            setRecorded(true)
            window.scrollTo({ top: 0 })
          }}
        />
      )}
      <ContributionHistory onUndo={() => setRecorded(false)} />
    </Screen>
  )
}
