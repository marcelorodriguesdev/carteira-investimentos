import Decimal from 'decimal.js'
import type { SimulatedItem } from '../api/contributions'

const integer = (value: string) => new Decimal(value).toFixed(0)

/** Opens up the score: each component, its weight and what drove it. */
export function ScoreBreakdown({ item }: { item: SimulatedItem }) {
  return (
    <div className="grid gap-5">
      <div>
        <p className="text-large-title tabular-nums">
          {integer(item.score!)} <span className="text-body font-normal text-secondary">de 100 pontos</span>
        </p>
        <p className="mt-1 text-secondary">{item.reason}</p>
      </div>
      {item.no_fundamentals && (
        <p className="rounded-xl bg-fill px-3 py-2 text-caption">
          Sem fundamentos disponíveis para este tipo de ativo. O score usa só os critérios abaixo.
        </p>
      )}
      {item.incomplete_data && (
        <p className="rounded-xl bg-fill px-3 py-2 text-caption">
          Dados incompletos: o que o Yahoo não informou conta como neutro (50 pontos).
        </p>
      )}
      <ul className="grid gap-5">
        {item.components.map((c) => (
          <li key={c.key}>
            <div className="flex items-baseline justify-between gap-3">
              <h3 className="font-semibold">{c.name}</h3>
              <span className="shrink-0 font-medium tabular-nums">{integer(c.points)}</span>
            </div>
            <div aria-hidden className="my-2 h-1.5 rounded-full bg-fill">
              <div className="h-full rounded-full bg-button" style={{ width: `${Number(c.points)}%` }} />
            </div>
            <p className="text-caption text-secondary">Peso {integer(c.weight)}</p>
            {c.warning && <p className="mt-1 text-caption font-medium">{c.warning}</p>}
            <dl className="mt-1 text-caption">
              {c.details.map((d) => (
                <div key={d.name} className="flex justify-between gap-4 py-1">
                  <dt className="text-secondary">{d.name}</dt>
                  <dd className="text-right">
                    {d.text}
                    {d.points !== null && <span className="text-secondary"> · {integer(d.points)} pts</span>}
                  </dd>
                </div>
              ))}
            </dl>
          </li>
        ))}
      </ul>
    </div>
  )
}
