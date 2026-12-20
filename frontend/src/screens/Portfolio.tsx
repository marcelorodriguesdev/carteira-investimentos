import { type ReactNode, useState } from 'react'
import Decimal from 'decimal.js'
import { useTags } from '../api/assets'
import { type Row, usePortfolio } from '../api/portfolio'
import { useCategories } from '../api/categories'
import { Button } from '../components/Button'
import { Card } from '../components/Card'
import { QueryState } from '../components/QueryState'
import { AssetForm } from '../components/AssetForm'
import { ValueForm } from '../components/ValueForm'
import { Icon } from '../components/Icon'
import { AssetRow } from '../components/AssetRow'
import { Dot } from '../components/Dot'
import { PortfolioSummary } from '../components/PortfolioSummary'
import { Sheet } from '../components/Sheet'
import { Screen } from '../components/Screen'
import { formatPercent } from '../lib/format'
import { showValue, useCurrency } from '../lib/currency'
import { useNow } from '../lib/time'

type SheetContent = { kind: 'new_value' } | { kind: 'update' | 'value'; assetId: number }

function Filter({ asset, onPress, children }: { asset: boolean; onPress: () => void; children: ReactNode }) {
  return (
    <button
      type="button"
      aria-pressed={asset}
      onClick={onPress}
      className={`flex min-h-11 shrink-0 items-center gap-2 rounded-full px-4 text-[0.9375rem] font-medium ${
        asset ? 'bg-button text-white' : 'bg-fill'
      }`}
    >
      {children}
    </button>
  )
}

/** Highest value first; assets without a known value or position at the end. */
function byValue(a: Row, b: Row) {
  const value = ({ value }: Row) => new Decimal(value?.brl ?? value?.usd ?? 0)
  return value(b).cmp(value(a))
}

export function Portfolio() {
  const categories = useCategories()
  const portfolio = usePortfolio()
  const { currency } = useCurrency()
  const now = useNow()
  const tags = useTags()
  const [categoryId, setCategoryId] = useState<number | null>(null)
  const [tagId, setTagId] = useState<number | null>(null)
  // The sheet keeps its content while closing, so it does not vanish mid-animation.
  const [sheet, setSheet] = useState<{ content: SheetContent; open: boolean; version: number } | null>(null)

  const openSheet = (content: SheetContent) => setSheet((f) => ({ content, open: true, version: (f?.version ?? 0) + 1 }))
  const close = () => setSheet((f) => f && { ...f, open: false })

  if (!categories.data || !portfolio.data) {
    return (
      <Screen title="Carteira" withCurrency>
        <Card>
          <QueryState
            error={categories.error ?? portfolio.error}
            retry={() => {
              categories.refetch()
              portfolio.refetch()
            }}
          />
        </Card>
      </Screen>
    )
  }

  const tagsInUse = (tags.data ?? []).filter((t) => t.asset_count > 0)
  // A tag that is no longer used must not keep filtering without showing on screen.
  const activeTag = tagsInUse.some((t) => t.id === tagId) ? tagId : null
  const visible = portfolio.data.rows
    .filter(
      ({ asset }) =>
        (categoryId === null || asset.category_id === categoryId) &&
        (activeTag === null || asset.tags.some((t) => t.id === activeTag)),
    )
    .sort(byValue)
  const totals = new Map(portfolio.data.categories.map((c) => [c.category_id, c]))
  const groups = categories.data
    .map((category) => ({ category, items: visible.filter((l) => l.asset.category_id === category.id) }))
    .filter((g) => g.items.length > 0)

  const content = sheet?.content
  const selected = content && content.kind !== 'new_value' ? portfolio.data.rows.find((l) => l.asset.id === content.assetId)?.asset : undefined

  return (
    <Screen title="Carteira" withCurrency>
      {portfolio.data.rows.length === 0 ? (
        <Card>
          <div className="flex flex-col items-center px-4 py-10 text-center">
            <span className="mb-4 text-accent">
              <Icon name="portfolio" size={48} />
            </span>
            <h2 className="text-title">Comece pelo primeiro ativo</h2>
            <p className="mt-2 mb-6 max-w-sm text-secondary">
              Cadastre o que você já tem ou algo que queira acompanhar.
            </p>
            <Button onClick={() => openSheet({ kind: 'new_value' })}>Adicionar ativo</Button>
          </div>
        </Card>
      ) : (
        <>
          <div className="flex justify-end">
            <Button className="inline-flex items-center gap-2" onClick={() => openSheet({ kind: 'new_value' })}>
              <Icon name="plus" size={18} />
              Adicionar ativo
            </Button>
          </div>
          <PortfolioSummary portfolio={portfolio.data} />
          <div role="group" aria-label="Filtrar por categoria" className="-mx-4 flex gap-2 overflow-x-auto px-4 py-1">
            <Filter asset={categoryId === null} onPress={() => setCategoryId(null)}>
              Todos
            </Filter>
            {categories.data.map((c) => (
              <Filter key={c.id} asset={categoryId === c.id} onPress={() => setCategoryId(c.id)}>
                {c.name}
              </Filter>
            ))}
          </div>
          {tagsInUse.length > 0 && (
            <div role="group" aria-label="Filtrar por tag" className="-mx-4 flex gap-2 overflow-x-auto px-4 py-1">
              {tagsInUse.map((t) => (
                <Filter key={t.id} asset={activeTag === t.id} onPress={() => setTagId(activeTag === t.id ? null : t.id)}>
                  <Dot color={t.color} />
                  {t.name}
                </Filter>
              ))}
            </div>
          )}

          {groups.map(({ category, items }) => (
            <Card
              key={category.id}
              title={category.name}
              aside={
                <p className="text-right tabular-nums">
                  <span className="font-semibold">{showValue(totals.get(category.id)!.total, currency)}</span>
                  <span className="block text-caption text-secondary">
                    {formatPercent(totals.get(category.id)!.percent ?? '0', 1)} da carteira
                  </span>
                </p>
              }
            >
              <ul className="-mx-2 divide-y divide-separator">
                {items.map((row) => (
                  <li key={row.asset.id}>
                    <AssetRow
                      row={row}
                      now={now}
                      onPress={() =>
                        openSheet({
                          kind: row.asset.pricing_mode === 'manual' ? 'value' : 'update',
                          assetId: row.asset.id,
                        })
                      }
                    />
                  </li>
                ))}
              </ul>
            </Card>
          ))}
          {groups.length === 0 && (
            <Card>
              <p className="py-6 text-center text-secondary">Nenhum ativo com esse filtro.</p>
            </Card>
          )}
        </>
      )}

      <Sheet
        title={content?.kind === 'new_value' ? 'Novo ativo' : (selected?.name ?? '')}
        open={sheet?.open ?? false}
        onClose={close}
      >
        {content?.kind === 'new_value' && (
          <AssetForm
            key={sheet!.version}
            categories={categories.data}
            initialCategory={categoryId ?? undefined}
            onDone={close}
          />
        )}
        {content?.kind === 'update' && selected && (
          <AssetForm key={sheet!.version} categories={categories.data} asset={selected} onDone={close} />
        )}
        {content?.kind === 'value' && selected && (
          <ValueForm
            key={sheet!.version}
            asset={selected}
            onDone={close}
            onEdit={() => openSheet({ kind: 'update', assetId: selected.id })}
          />
        )}
      </Sheet>
    </Screen>
  )
}
