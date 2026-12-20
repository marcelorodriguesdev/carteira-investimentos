import Decimal from 'decimal.js'
import { type CSSProperties, useState } from 'react'
import { type Category, useCategories, useSaveTargets } from '../api/categories'
import { Button } from '../components/Button'
import { Card } from '../components/Card'
import { QueryState, ErrorMessage } from '../components/QueryState'
import { Dot } from '../components/Dot'
import { Donut } from '../components/Donut'
import { Screen } from '../components/Screen'
import { Sheet } from '../components/Sheet'
import { PercentField } from '../components/PercentField'
import { AssetTargets } from '../components/AssetTargets'
import { usePortfolio } from '../api/portfolio'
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
        <>
          <Editor categories={data} />
          <WithinCategories categories={data} />
        </>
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
              <div className="flex items-center gap-3">
                <Dot color={category.color} />
                <label htmlFor={`meta-${category.id}`} className="flex-1 font-medium">
                  {category.name}
                </label>
                <PercentField
                  label={`Meta de ${category.name}, em %`}
                  value={targets[i]!}
                  disabled={save.isPending}
                  onChange={(v) => change(targets.map((m, j) => (j === i ? v : m)), i)}
                />
              </div>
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

/** Optional: each asset's share inside its category. Without it, the split follows the ratings. */
function WithinCategories({ categories }: { categories: Category[] }) {
  const portfolio = usePortfolio()
  const [sheet, setSheet] = useState<{ categoryId: number; open: boolean; version: number } | null>(null)
  if (!portfolio.data) return null

  const assetsOf = (id: number) => portfolio.data.rows.map((r) => r.asset).filter((a) => a.category_id === id)
  const withAssets = categories.filter((c) => assetsOf(c.id).length > 0)
  if (withAssets.length === 0) return null
  const chosen = categories.find((c) => c.id === sheet?.categoryId)

  return (
    <Card title="Dentro de cada categoria">
      <p className="-mt-1 mb-3 text-caption text-secondary">
        Opcional. Sem isso, o aporte de cada categoria se divide pelas notas dos ativos.
      </p>
      <ul className="-mx-2 divide-y divide-separator">
        {withAssets.map((category) => {
          const assets = assetsOf(category.id)
          const custom = assets.some((a) => a.category_target !== null)
          const parts = [...assets]
            .sort((a, b) => Number(b.category_target ?? 0) - Number(a.category_target ?? 0))
            .map((a) => `${a.ticker ?? a.name} ${formatPercent(a.category_target ?? '0')}`)
          return (
            <li key={category.id}>
              <button
                type="button"
                className="flex min-h-14 w-full items-center gap-3 rounded-xl px-2 py-2 text-left active:bg-fill"
                onClick={() => setSheet((s) => ({ categoryId: category.id, open: true, version: (s?.version ?? 0) + 1 }))}
              >
                <Dot color={category.color} />
                <span className="flex-1">
                  <span className="block font-medium">{category.name}</span>
                  <span className="block text-caption text-secondary">
                    {custom ? parts.join(' · ') : 'Pelas notas dos ativos'}
                  </span>
                </span>
                <span className="text-accent">{custom ? 'Editar' : 'Definir % por ativo'}</span>
              </button>
            </li>
          )
        })}
      </ul>
      <Sheet
        title={chosen ? `% dentro de ${chosen.name}` : ''}
        open={sheet?.open ?? false}
        onClose={() => setSheet((s) => s && { ...s, open: false })}
      >
        {chosen && (
          <AssetTargets
            key={sheet!.version}
            category={chosen}
            assets={assetsOf(chosen.id)}
            onDone={() => setSheet((s) => s && { ...s, open: false })}
          />
        )}
      </Sheet>
    </Card>
  )
}
