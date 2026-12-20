import { type Cor, useCategorias } from '../api/categorias'
import { formatarPercentual } from '../lib/formato'

const FUNDO: Record<Cor, string> = {
  azul: 'bg-azul',
  laranja: 'bg-laranja',
  roxo: 'bg-roxo',
  verde: 'bg-verde',
}

export function ListaCategorias() {
  const { data, isPending, isError, refetch } = useCategorias()

  if (isPending) return <p className="text-secundario">Carregando…</p>
  if (isError) {
    return (
      <div role="alert">
        <p>Não foi possível carregar as categorias.</p>
        <button type="button" onClick={() => refetch()} className="min-h-11 font-medium text-destaque">
          Tentar de novo
        </button>
      </div>
    )
  }
  return (
    <ul className="divide-y divide-divisor">
      {data.map((categoria) => (
        <li key={categoria.id} className="flex min-h-12 items-center gap-3">
          <span aria-hidden className={`size-3 rounded-full ${FUNDO[categoria.cor]}`} />
          <span className="flex-1">{categoria.nome}</span>
          <span className="text-secundario tabular-nums">{formatarPercentual(categoria.meta_percentual)}</span>
        </li>
      ))}
    </ul>
  )
}
