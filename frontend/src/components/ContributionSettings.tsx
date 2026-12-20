import { type FormEvent, useState } from 'react'
import { type EngineSettings, useSettings, useSaveSettings } from '../api/contributions'
import { parseDecimal, toField } from '../lib/format'
import { Button } from './Button'
import { Field } from './Field'
import { QueryState, ErrorMessage } from './QueryState'

const GROUPS: { title: string; rating: string; fields: [key: string, label: string, places: number][] }[] = [
  {
    title: 'Pesos para ações',
    rating: 'Quanto cada critério conta no score. Vale a proporção entre eles.',
    fields: [
      ['weight_buffett', 'Qualidade e preço (Buffett)', 0],
      ['weight_lynch', 'Crescimento (Lynch)', 0],
      ['weight_drawdown', 'Em baixa', 0],
      ['weight_deficit', 'Espaço até o alvo', 0],
      ['weight_rating', 'Minha nota', 0],
    ],
  },
  {
    title: 'Pesos para ETFs, FIIs, cripto e renda fixa',
    rating: 'A renda fixa não usa “Em baixa”.',
    fields: [
      ['no_fundamentals_drawdown', 'Em baixa', 0],
      ['no_fundamentals_deficit', 'Espaço até o alvo', 0],
      ['no_fundamentals_rating', 'Minha nota', 0],
    ],
  },
  {
    title: 'Limites',
    rating: 'Abaixo da qualidade mínima, a queda de uma ação não conta como oportunidade.',
    fields: [
      ['quality_floor', 'Qualidade mínima (0 a 100)', 0],
      ['max_concentration', 'Máximo por ativo em cada categoria (%)', 0],
      ['min_per_asset', 'Valor mínimo por ativo (R$)', 2],
    ],
  },
  {
    title: 'Faixas de preço das ações',
    rating: 'No limite barato ou abaixo, pontuação máxima. No caro ou acima, zero.',
    fields: [
      ['pe_cheap', 'P/L barato', 2],
      ['pe_expensive', 'P/L caro', 2],
      ['pb_cheap', 'P/VP barato', 2],
      ['pb_expensive', 'P/VP caro', 2],
    ],
  },
]

export function ContributionSettings() {
  const { data, error, refetch } = useSettings()
  return data ? <SettingsForm current={data.current} default={data.default} /> : <QueryState error={error} retry={refetch} />
}

const toTexts = (data: EngineSettings) =>
  Object.fromEntries(Object.entries(data).map(([k, v]) => [k, typeof v === 'string' ? toField(v) : v]))

function SettingsForm({ current, default: defaults }: { current: EngineSettings; default: EngineSettings }) {
  const [fields, setFields] = useState(() => toTexts(current))
  const [tried, setTried] = useState(false)
  const save = useSaveSettings()

  const ler = (key: string, places: number) => parseDecimal(String(fields[key]), places)
  const invalid = GROUPS.some((g) => g.fields.some(([key, , places]) => ler(key, places) === null))

  function change(updated: EngineSettings) {
    save.reset()
    setFields(updated)
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    setTried(true)
    if (invalid) return
    const numbers = GROUPS.flatMap((g) => g.fields.map(([key, , places]) => [key, ler(key, places)!]))
    save.mutate({ ...Object.fromEntries(numbers), whole_shares_b3: fields.whole_shares_b3! })
  }

  return (
    <form onSubmit={submit} noValidate className="grid gap-6">
      {GROUPS.map((g) => (
        <fieldset key={g.title}>
          <legend className="font-semibold">{g.title}</legend>
          <p className="mb-3 text-caption text-secondary">{g.rating}</p>
          <div className="grid items-end gap-3 sm:grid-cols-2">
            {g.fields.map(([key, label, places]) => (
              <Field
                key={key}
                label={label}
                inputMode={places ? 'decimal' : 'numeric'}
                value={String(fields[key])}
                error={tried && ler(key, places) === null ? 'Número inválido' : null}
                onChange={(e) => change({ ...fields, [key]: e.target.value })}
              />
            ))}
          </div>
        </fieldset>
      ))}
      <label className="flex min-h-11 cursor-pointer items-center gap-3">
        <input
          type="checkbox"
          className="size-6 shrink-0 accent-button"
          checked={fields.whole_shares_b3 === true}
          onChange={(e) => change({ ...fields, whole_shares_b3: e.target.checked })}
        />
        Comprar ativos da B3 só em cotas inteiras
      </label>
      <ErrorMessage error={save.error} />
      <p role="status" className={save.isSuccess ? 'text-caption font-medium' : 'sr-only'}>
        {save.isSuccess && 'Salvo. Vale a partir da próxima simulação.'}
      </p>
      <div className="grid grid-cols-2 gap-3">
        <Button variant="secondary" onClick={() => change(toTexts(defaults))}>
          Voltar ao padrão
        </Button>
        <Button type="submit" disabled={save.isPending}>
          Salvar
        </Button>
      </div>
    </form>
  )
}
