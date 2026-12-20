import { type FormEvent, useState } from 'react'
import { type Tag, useUpdateTag, useRemoveTag, useTags } from '../api/assets'
import { COLOR_NAMES, COLORS } from '../lib/colors'
import { Button } from './Button'
import { RemoveButton } from './RemoveButton'
import { Field } from './Field'
import { QueryState, ErrorMessage } from './QueryState'
import { Dot } from './Dot'
import { Sheet } from './Sheet'

export function TagManager() {
  const tags = useTags()
  const [sheet, setSheet] = useState<{ tag: Tag; total: number; open: boolean; version: number } | null>(null)
  const close = () => setSheet((f) => f && { ...f, open: false })

  if (!tags.data) return <QueryState error={tags.error} retry={tags.refetch} />
  return (
    <>
      {tags.data.length === 0 && (
        <p className="text-secondary">Crie tags ao cadastrar um ativo, para saber em qual banco ou corretora ele está.</p>
      )}
      <ul className="divide-y divide-separator">
        {tags.data.map(({ asset_count, ...tag }) => (
          <li key={tag.id}>
            <button
              type="button"
              onClick={() => setSheet((f) => ({ tag, total: asset_count, open: true, version: (f?.version ?? 0) + 1 }))}
              className="flex min-h-12 w-full items-center gap-3 text-left"
            >
              <Dot color={tag.color} />
              <span className="flex-1">{tag.name}</span>
              <span className="text-caption text-secondary">
                {asset_count === 1 ? '1 ativo' : `${asset_count} ativos`}
              </span>
            </button>
          </li>
        ))}
      </ul>
      <Sheet title="Editar tag" open={sheet?.open ?? false} onClose={close}>
        {sheet && <FormTag key={sheet.version} tag={sheet.tag} total={sheet.total} onDone={close} />}
      </Sheet>
    </>
  )
}

function FormTag({ tag, total, onDone }: { tag: Tag; total: number; onDone: () => void }) {
  const [name, setName] = useState(tag.name)
  const [color, setColor] = useState(tag.color)
  const update = useUpdateTag()
  const remove = useRemoveTag()
  const pending = update.isPending || remove.isPending

  function submit(event: FormEvent) {
    event.preventDefault()
    update.mutate({ id: tag.id, name, color }, { onSuccess: onDone })
  }

  return (
    <form onSubmit={submit} className="grid gap-5">
      <Field label="Nome" required maxLength={40} value={name} onChange={(e) => setName(e.target.value)} />
      <fieldset>
        <legend className="mb-1.5 text-caption font-medium text-secondary">Cor</legend>
        <div className="grid grid-cols-2 gap-2">
          {COLORS.map((option) => (
            <label
              key={option}
              className="flex min-h-11 cursor-pointer items-center gap-3 rounded-xl px-3 has-checked:bg-fill has-focus-visible:outline-3 has-focus-visible:outline-accent"
            >
              <input
                type="radio"
                name="color"
                className="sr-only"
                checked={color === option}
                onChange={() => setColor(option)}
              />
              <Dot color={option} />
              <span className="flex-1">{COLOR_NAMES[option]}</span>
              {color === option && <span aria-hidden>✓</span>}
            </label>
          ))}
        </div>
      </fieldset>
      <ErrorMessage error={update.error} />
      <Button type="submit" disabled={pending || !name.trim()}>
        Salvar
      </Button>
      <RemoveButton
        label="Remover tag"
        warning={
          total === 0
            ? 'Nenhum ativo usa esta tag.'
            : `A tag sai de ${total === 1 ? '1 ativo' : `${total} ativos`}. Os ativos continuam na carteira.`
        }
        pending={pending}
        error={remove.error}
        onConfirm={() => remove.mutate(tag.id, { onSuccess: onDone })}
      />
    </form>
  )
}
