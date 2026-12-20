import type { Tag } from '../api/ativos'
import { Ponto } from './Ponto'

export function EtiquetaTag({ tag }: { tag: Tag }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-preenchimento px-2.5 py-0.5 text-nota">
      <Ponto cor={tag.cor} />
      {tag.nome}
    </span>
  )
}
