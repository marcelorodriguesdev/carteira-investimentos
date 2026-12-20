import { useId, useState } from 'react'
import { type Tag, useCreateTag, useTags } from '../api/assets'
import { ErrorMessage } from './QueryState'
import { Dot } from './Dot'

interface Props {
  selected: Tag[]
  onChange: (tags: Tag[]) => void
}

const equal = (a: string, b: string) => a.toLocaleLowerCase('pt-BR') === b.toLocaleLowerCase('pt-BR')

/** Picks existing tags or creates a new one from what was typed. */
export function TagPicker({ selected, onChange }: Props) {
  const id = useId()
  const [text, setText] = useState('')
  const tags = useTags()
  const create = useCreateTag()

  const search = text.trim()
  const available = (tags.data ?? []).filter((t) => !selected.some((s) => s.id === t.id))
  const suggestions = available.filter((t) =>
    t.name.toLocaleLowerCase('pt-BR').includes(search.toLocaleLowerCase('pt-BR')),
  )
  const canCreate = search !== '' && tags.isSuccess && !tags.data.some((t) => equal(t.name, search))

  function choose(tag: Tag) {
    onChange([...selected, tag])
    setText('')
  }

  function confirm() {
    const exact = available.find((t) => equal(t.name, search))
    if (exact) choose(exact)
    else if (canCreate && !create.isPending) create.mutate(search, { onSuccess: choose })
  }

  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-caption font-medium text-secondary">
        Onde está aplicado
      </label>
      {selected.length > 0 && (
        <ul className="mb-2 flex flex-wrap gap-2">
          {selected.map((tag) => (
            <li key={tag.id}>
              <button
                type="button"
                aria-label={`Tirar ${tag.name}`}
                onClick={() => onChange(selected.filter((t) => t.id !== tag.id))}
                className="flex min-h-11 items-center gap-2 rounded-full bg-fill px-4"
              >
                <Dot color={tag.color} />
                {tag.name}
                <span aria-hidden className="text-secondary">
                  ✕
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
      <input
        id={id}
        type="text"
        autoComplete="off"
        maxLength={40}
        className="field"
        placeholder="Banco ou corretora"
        value={text}
        onChange={(e) => {
          create.reset()
          setText(e.target.value)
        }}
        onKeyDown={(e) => {
          if (e.key !== 'Enter') return
          e.preventDefault() // does not submit the form
          confirm()
        }}
      />
      {(suggestions.length > 0 || canCreate) && (
        <ul className="mt-2 flex flex-wrap gap-2">
          {suggestions.slice(0, 8).map((tag) => (
            <li key={tag.id}>
              <button
                type="button"
                aria-label={`Adicionar ${tag.name}`}
                onClick={() => choose(tag)}
                className="flex min-h-11 items-center gap-2 rounded-full border border-separator px-4"
              >
                <Dot color={tag.color} />
                {tag.name}
              </button>
            </li>
          ))}
          {canCreate && (
            <li>
              <button
                type="button"
                disabled={create.isPending}
                onClick={confirm}
                className="min-h-11 rounded-full border border-separator px-4 font-medium text-accent"
              >
                Criar “{search}”
              </button>
            </li>
          )}
        </ul>
      )}
      <ErrorMessage error={create.error} />
    </div>
  )
}
