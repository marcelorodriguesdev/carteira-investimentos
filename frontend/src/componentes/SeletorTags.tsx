import { useId, useState } from 'react'
import { type Tag, useCriarTag, useTags } from '../api/ativos'
import { MensagemErro } from './Estado'
import { Ponto } from './Ponto'

interface Props {
  selecionadas: Tag[]
  aoMudar: (tags: Tag[]) => void
}

const igual = (a: string, b: string) => a.toLocaleLowerCase('pt-BR') === b.toLocaleLowerCase('pt-BR')

/** Escolhe tags existentes ou cria uma nova com o que foi digitado. */
export function SeletorTags({ selecionadas, aoMudar }: Props) {
  const id = useId()
  const [texto, setTexto] = useState('')
  const tags = useTags()
  const criar = useCriarTag()

  const busca = texto.trim()
  const disponiveis = (tags.data ?? []).filter((t) => !selecionadas.some((s) => s.id === t.id))
  const sugestoes = disponiveis.filter((t) =>
    t.nome.toLocaleLowerCase('pt-BR').includes(busca.toLocaleLowerCase('pt-BR')),
  )
  const podeCriar = busca !== '' && tags.isSuccess && !tags.data.some((t) => igual(t.nome, busca))

  function escolher(tag: Tag) {
    aoMudar([...selecionadas, tag])
    setTexto('')
  }

  function confirmar() {
    const exata = disponiveis.find((t) => igual(t.nome, busca))
    if (exata) escolher(exata)
    else if (podeCriar && !criar.isPending) criar.mutate(busca, { onSuccess: escolher })
  }

  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-nota font-medium text-secundario">
        Onde está aplicado
      </label>
      {selecionadas.length > 0 && (
        <ul className="mb-2 flex flex-wrap gap-2">
          {selecionadas.map((tag) => (
            <li key={tag.id}>
              <button
                type="button"
                aria-label={`Tirar ${tag.nome}`}
                onClick={() => aoMudar(selecionadas.filter((t) => t.id !== tag.id))}
                className="flex min-h-11 items-center gap-2 rounded-full bg-preenchimento px-4"
              >
                <Ponto cor={tag.cor} />
                {tag.nome}
                <span aria-hidden className="text-secundario">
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
        className="campo"
        placeholder="Banco ou corretora"
        value={texto}
        onChange={(e) => {
          criar.reset()
          setTexto(e.target.value)
        }}
        onKeyDown={(e) => {
          if (e.key !== 'Enter') return
          e.preventDefault() // não envia o formulário
          confirmar()
        }}
      />
      {(sugestoes.length > 0 || podeCriar) && (
        <ul className="mt-2 flex flex-wrap gap-2">
          {sugestoes.slice(0, 8).map((tag) => (
            <li key={tag.id}>
              <button
                type="button"
                aria-label={`Adicionar ${tag.nome}`}
                onClick={() => escolher(tag)}
                className="flex min-h-11 items-center gap-2 rounded-full border border-divisor px-4"
              >
                <Ponto cor={tag.cor} />
                {tag.nome}
              </button>
            </li>
          ))}
          {podeCriar && (
            <li>
              <button
                type="button"
                disabled={criar.isPending}
                onClick={confirmar}
                className="min-h-11 rounded-full border border-divisor px-4 font-medium text-destaque"
              >
                Criar “{busca}”
              </button>
            </li>
          )}
        </ul>
      )}
      <MensagemErro erro={criar.error} />
    </div>
  )
}
