import Decimal from 'decimal.js'
import type { ItemSimulado } from '../api/aportes'

const inteiro = (valor: string) => new Decimal(valor).toFixed(0)

/** Abre a conta do score: cada componente, seu peso e o que pesou nele. */
export function ExplicacaoScore({ item }: { item: ItemSimulado }) {
  return (
    <div className="grid gap-5">
      <div>
        <p className="text-titulo-grande tabular-nums">
          {inteiro(item.score!)} <span className="text-corpo font-normal text-secundario">de 100 pontos</span>
        </p>
        <p className="mt-1 text-secundario">{item.motivo}</p>
      </div>
      {item.sem_fundamentos && (
        <p className="rounded-xl bg-preenchimento px-3 py-2 text-nota">
          Sem fundamentos disponíveis para este tipo de ativo. O score usa só os critérios abaixo.
        </p>
      )}
      {item.dados_incompletos && (
        <p className="rounded-xl bg-preenchimento px-3 py-2 text-nota">
          Dados incompletos: o que o Yahoo não informou conta como neutro (50 pontos).
        </p>
      )}
      <ul className="grid gap-5">
        {item.componentes.map((c) => (
          <li key={c.chave}>
            <div className="flex items-baseline justify-between gap-3">
              <h3 className="font-semibold">{c.nome}</h3>
              <span className="shrink-0 font-medium tabular-nums">{inteiro(c.pontos)}</span>
            </div>
            <div aria-hidden className="my-2 h-1.5 rounded-full bg-preenchimento">
              <div className="h-full rounded-full bg-botao" style={{ width: `${Number(c.pontos)}%` }} />
            </div>
            <p className="text-nota text-secundario">Peso {inteiro(c.peso)}</p>
            {c.aviso && <p className="mt-1 text-nota font-medium">{c.aviso}</p>}
            <dl className="mt-1 text-nota">
              {c.detalhes.map((d) => (
                <div key={d.nome} className="flex justify-between gap-4 py-1">
                  <dt className="text-secundario">{d.nome}</dt>
                  <dd className="text-right">
                    {d.texto}
                    {d.pontos !== null && <span className="text-secundario"> · {inteiro(d.pontos)} pts</span>}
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
