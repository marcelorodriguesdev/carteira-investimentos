import { type Cor, corCss } from '../lib/cores'

export function Ponto({ cor }: { cor: Cor }) {
  return <span aria-hidden className="inline-block size-3 shrink-0 rounded-full" style={{ background: corCss(cor) }} />
}
