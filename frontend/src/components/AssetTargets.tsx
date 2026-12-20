import Decimal from 'decimal.js'
import { type CSSProperties, useState } from 'react'
import type { Asset } from '../api/assets'
import { type Category, useSaveAssetTargets } from '../api/categories'
import { colorCss } from '../lib/colors'
import { formatPercent } from '../lib/format'
import { fillRemainder, TOTAL } from '../lib/targets'
import { Button } from './Button'
import { PercentField } from './PercentField'
import { ErrorMessage } from './QueryState'

const toText = (hundredths: number) => new Decimal(hundredths).div(100).toFixed()
const show = (hundredths: number) => formatPercent(toText(hundredths))

/** Starting point: the saved shares, or an even split when the category still goes by rating. */
function initial(assets: Asset[]): number[] {
  if (assets.some((a) => a.category_target !== null)) {
    return assets.map((a) => new Decimal(a.category_target ?? 0).times(100).toNumber())
  }
  return assets.length ? spreadEvenly(assets.length) : []
}

/** Whole percentage points that add up to 100%. */
function spreadEvenly(count: number): number[] {
  const base = Math.floor(TOTAL / count / 100) * 100
  const result = Array.from({ length: count }, () => base)
  let left = TOTAL - base * count
  for (let i = 0; left > 0; i = (i + 1) % count, left -= 100) result[i]! += 100
  return result
}

/** Each asset's share of its category. Saving needs 100%; "Usar as notas" goes back to ratings. */
export function AssetTargets({ category, assets, onDone }: { category: Category; assets: Asset[]; onDone: () => void }) {
  const [targets, setTargets] = useState(() => initial(assets))
  const [last, setLast] = useState<number | null>(null)
  const save = useSaveAssetTargets(category.id)
  const custom = assets.some((a) => a.category_target !== null)

  const totalSum = targets.reduce((a, b) => a + b, 0)
  const shortfall = TOTAL - totalSum

  function change(i: number, value: number) {
    save.reset()
    setLast(i)
    setTargets(targets.map((t, j) => (j === i ? value : t)))
  }

  return (
    <div className="grid gap-5">
      <p className="text-secondary">
        Quanto cada ativo deve ter dentro de {category.name}. O aporte vai para quem estiver mais longe da sua parte.
        Com 0%, o ativo não recebe aporte.
      </p>

      <ul className="grid gap-4">
        {assets.map((asset, i) => (
          <li key={asset.id}>
            <div className="flex items-center gap-3">
              <label htmlFor={`asset-target-${asset.id}`} className="flex-1 font-medium">
                {asset.name}
                {asset.ticker && <span className="ml-2 text-caption text-secondary">{asset.ticker}</span>}
              </label>
              <PercentField
                label={`Parte de ${asset.name}, em %`}
                value={targets[i]!}
                disabled={save.isPending}
                onChange={(v) => change(i, v)}
              />
            </div>
            <input
              id={`asset-target-${asset.id}`}
              type="range"
              className="slider"
              min={0}
              max={100}
              step={1}
              value={targets[i]! / 100}
              disabled={save.isPending}
              aria-valuetext={show(targets[i]!)}
              style={
                { '--ui-brand': colorCss(category.color), '--filled': `${targets[i]! / 100}%` } as CSSProperties
              }
              onChange={(e) => change(i, e.target.valueAsNumber * 100)}
            />
          </li>
        ))}
      </ul>

      <div role="status" className="min-h-6 text-center text-caption font-medium">
        {shortfall === 0 ? (
          <span className="text-secondary">Total: 100%</span>
        ) : (
          <span className="text-danger">
            {shortfall > 0 ? `Faltam ${show(shortfall)}` : `Passou ${show(-shortfall)}`}. As partes precisam somar 100%.
          </span>
        )}
      </div>
      <ErrorMessage error={save.error} />

      <div className="grid gap-3">
        {shortfall !== 0 && last !== null && assets.length > 1 && (
          <Button variant="secondary" onClick={() => setTargets(fillRemainder(targets, last))}>
            Manter {assets[last]!.name} e ajustar os outros
          </Button>
        )}
        <Button
          disabled={shortfall !== 0 || save.isPending}
          onClick={() =>
            save.mutate(
              assets.map((a, i) => ({ asset_id: a.id, target_percent: toText(targets[i]!) })),
              { onSuccess: onDone },
            )
          }
        >
          {save.isPending ? 'Salvando…' : 'Salvar'}
        </Button>
        {custom && (
          <Button variant="secondary" disabled={save.isPending} onClick={() => save.mutate([], { onSuccess: onDone })}>
            Voltar a dividir pelas notas
          </Button>
        )}
      </div>
    </div>
  )
}
