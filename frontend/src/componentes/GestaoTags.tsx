import { type FormEvent, useState } from 'react'
import { type Tag, useEditarTag, useRemoverTag, useTags } from '../api/ativos'
import { CORES } from '../lib/cores'
import { Botao } from './Botao'
import { BotaoRemover } from './BotaoRemover'
import { Campo } from './Campo'
import { Estado, MensagemErro } from './Estado'
import { Ponto } from './Ponto'
import { Sheet } from './Sheet'

export function GestaoTags() {
  const tags = useTags()
  const [folha, setFolha] = useState<{ tag: Tag; total: number; aberta: boolean; vez: number } | null>(null)
  const fechar = () => setFolha((f) => f && { ...f, aberta: false })

  if (!tags.data) return <Estado erro={tags.error} tentar={tags.refetch} />
  return (
    <>
      {tags.data.length === 0 && (
        <p className="text-secundario">Crie tags ao cadastrar um ativo, para saber em qual banco ou corretora ele está.</p>
      )}
      <ul className="divide-y divide-divisor">
        {tags.data.map(({ total_ativos, ...tag }) => (
          <li key={tag.id}>
            <button
              type="button"
              onClick={() => setFolha((f) => ({ tag, total: total_ativos, aberta: true, vez: (f?.vez ?? 0) + 1 }))}
              className="flex min-h-12 w-full items-center gap-3 text-left"
            >
              <Ponto cor={tag.cor} />
              <span className="flex-1">{tag.nome}</span>
              <span className="text-nota text-secundario">
                {total_ativos === 1 ? '1 ativo' : `${total_ativos} ativos`}
              </span>
            </button>
          </li>
        ))}
      </ul>
      <Sheet titulo="Editar tag" aberta={folha?.aberta ?? false} aoFechar={fechar}>
        {folha && <FormTag key={folha.vez} tag={folha.tag} total={folha.total} aoTerminar={fechar} />}
      </Sheet>
    </>
  )
}

function FormTag({ tag, total, aoTerminar }: { tag: Tag; total: number; aoTerminar: () => void }) {
  const [nome, setNome] = useState(tag.nome)
  const [cor, setCor] = useState(tag.cor)
  const editar = useEditarTag()
  const remover = useRemoverTag()
  const pendente = editar.isPending || remover.isPending

  function enviar(evento: FormEvent) {
    evento.preventDefault()
    editar.mutate({ id: tag.id, nome, cor }, { onSuccess: aoTerminar })
  }

  return (
    <form onSubmit={enviar} className="grid gap-5">
      <Campo rotulo="Nome" required maxLength={40} value={nome} onChange={(e) => setNome(e.target.value)} />
      <fieldset>
        <legend className="mb-1.5 text-nota font-medium text-secundario">Cor</legend>
        <div className="grid grid-cols-2 gap-2">
          {CORES.map((opcao) => (
            <label
              key={opcao}
              className="flex min-h-11 cursor-pointer items-center gap-3 rounded-xl px-3 capitalize has-checked:bg-preenchimento has-focus-visible:outline-3 has-focus-visible:outline-destaque"
            >
              <input
                type="radio"
                name="cor"
                className="sr-only"
                checked={cor === opcao}
                onChange={() => setCor(opcao)}
              />
              <Ponto cor={opcao} />
              <span className="flex-1">{opcao}</span>
              {cor === opcao && <span aria-hidden>✓</span>}
            </label>
          ))}
        </div>
      </fieldset>
      <MensagemErro erro={editar.error} />
      <Botao type="submit" disabled={pendente || !nome.trim()}>
        Salvar
      </Botao>
      <BotaoRemover
        rotulo="Remover tag"
        aviso={
          total === 0
            ? 'Nenhum ativo usa esta tag.'
            : `A tag sai de ${total === 1 ? '1 ativo' : `${total} ativos`}. Os ativos continuam na carteira.`
        }
        pendente={pendente}
        erro={remover.error}
        aoConfirmar={() => remover.mutate(tag.id, { onSuccess: aoTerminar })}
      />
    </form>
  )
}
