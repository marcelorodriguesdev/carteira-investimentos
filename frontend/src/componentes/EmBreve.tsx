import { Card } from './Card'
import { Icone, type NomeIcone } from './Icone'

export function EmBreve({ icone, titulo, texto }: { icone: NomeIcone; titulo: string; texto: string }) {
  return (
    <Card>
      <div className="flex flex-col items-center px-4 py-10 text-center">
        <span className="mb-4 text-destaque">
          <Icone nome={icone} tamanho={48} />
        </span>
        <h2 className="text-titulo">{titulo}</h2>
        <p className="mt-2 max-w-sm text-secundario">{texto}</p>
      </div>
    </Card>
  )
}
