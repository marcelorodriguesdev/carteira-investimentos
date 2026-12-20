import Decimal from 'decimal.js'
import { type CSSProperties, useState } from 'react'
import { type Category, useCategories, useSaveTargets } from '../api/categories'
import { Button } from '../components/Button'
import { Card } from '../components/Card'
import { QueryState, ErrorMessage } from '../components/QueryState'
import { Dot } from '../components/Dot'
import { Donut } from '../components/Donut'
import { Screen } from '../components/Screen'
import { colorCss } from '../lib/colors'
import { formatPercent } from '../lib/format'
import { fillRemainder, TOTAL } from '../lib/targets'

const toText = (hundredths: number) => new Decimal(hundredths).div(100).toFixed()
const show = (hundredths: number) => formatPercent(toText(hundredths))

export function Targets() {
  const { data, error, refetch } = useCategories()
  return (
    <Screen title="Metas">
      {data ? (
        <Editor categories={data} />
      ) : (
        <Card>
          <QueryState error={error} retry={refetch} />
        </Card>
      )}
    </Screen>
  )
}

function Editor({ categories }: { categories: Category[] }) {
  const saved = categories.map((c) => new Decimal(c.target_percent).times(100).toNumber())
  const [draft, setDraft] = useState<{ targets: number[]; last: number } | null>(null)
  const save = useSaveTargets()

  const targets = draft?.targets ?? saved
  const totalSum = targets.reduce((a, b) => a + b, 0)
  const shortfall = TOTAL - totalSum
  const changed = targets.some((m, i) => m !== saved[i])

  function change(updated: number[], last: number) {
    save.reset()
    setDraft({ targets: updated, last })
  }

  function confirm() {
    save.mutate(
      categories.map((c, i) => ({ category_id: c.id, target_percent: toText(targets[i]!) })),
      { onSuccess: () => setDraft(null) },
    )
  }

  return (
    <>
      <Card>
        <Donut
          slices={[
            ...categories.map((c, i) => ({
              name: c.name,
              value: targets[i]!,
              color: colorCss(c.color),
              label: show(targets[i]!),
            })),
            { name: 'a distribuir', value: Math.max(0, shortfall), color: 'var(--ui-fill)', label: show(shortfall) },
          ]}
        >
          <span className="text-caption text-secondary">Total</span>
          <span className={`text-large-title tabular-nums ${shortfall ? 'text-danger' : ''}`}>{show(totalSum)}</span>
        </Donut>
      </Card>

      <Card>
        <ul className="grid gap-4">
          {categories.map((category, i) => (
            <li key={category.id}>
              <label htmlFor={`meta-${category.id}`} className="flex items-center gap-3">
                <Dot color={category.color} />
                <span className="flex-1 font-medium">{category.name}</span>
                <span className="text-title tabular-nums">{show(targets[i]!)}</span>
              </label>
              <input
                id={`meta-${category.id}`}
                type="range"
                className="slider"
                min={0}
                max={100}
                step={1}
                value={targets[i]! / 100}
                disabled={save.isPending}
                aria-valuetext={show(targets[i]!)}
                style={
                  {
                    '--ui-brand': colorCss(category.color),
                    '--filled': `${targets[i]! / 100}%`,
                  } as CSSProperties
                }
                onChange={(e) =>
                  change(
                    targets.map((m, j) => (j === i ? e.target.valueAsNumber * 100 : m)),
                    i,
                  )
                }
              />
            </li>
          ))}
        </ul>
      </Card>

      <div className="grid gap-3">
        <div role="status" className="min-h-6 text-center text-caption font-medium">
          {shortfall !== 0 && (
            <span className="text-danger">
              {shortfall > 0 ? `Faltam ${show(shortfall)}` : `Passou ${show(-shortfall)}`}. As metas precisam somar 100%.
            </span>
          )}
          {save.isSuccess && !changed && <span className="text-success">✓ Metas salvas</span>}
        </div>
        <ErrorMessage error={save.error} />
        {shortfall !== 0 && draft && (
          <Button
            variant="secondary"
            onClick={() => change(fillRemainder(targets, draft.last), draft.last)}
          >
            Manter {categories[draft.last]!.name} e ajustar as outras
          </Button>
        )}
        <Button disabled={shortfall !== 0 || !changed || save.isPending} onClick={confirm}>
          {save.isPending ? 'Salvando…' : 'Salvar'}
        </Button>
      </div>
    </>
  )
}
