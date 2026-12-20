import { useCategorias } from '../api/categorias'
import { formatarPercentual } from '../lib/formato'
import { Estado } from './Estado'
import { Ponto } from './Ponto'

export function ListaCategorias() {
  const { data, error, refetch } = useCategorias()
  if (!data) return <Estado erro={error} tentar={refetch} />

  return (
    <ul className="divide-y divide-divisor">
      {data.map((categoria) => (
        <li key={categoria.id} className="flex min-h-12 items-center gap-3">
          <Ponto cor={categoria.cor} />
          <span className="flex-1">{categoria.nome}</span>
          <span className="text-secundario tabular-nums">{formatarPercentual(categoria.meta_percentual)}</span>
        </li>
      ))}
    </ul>
  )
}
