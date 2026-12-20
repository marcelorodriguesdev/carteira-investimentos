import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { Icone } from './Icone'

/** Moldura comum: título grande e atalho para os ajustes. */
export function Tela({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <main className="mx-auto max-w-3xl px-4 pt-[max(1.25rem,env(safe-area-inset-top))] pb-[calc(6rem+env(safe-area-inset-bottom))] md:px-8 md:pt-8 md:pb-12">
      <header className="mb-5 flex items-center justify-between gap-4">
        <h1 className="text-titulo-grande">{titulo}</h1>
        <Link
          to="/ajustes"
          aria-label="Ajustes"
          className="grid size-11 shrink-0 place-items-center rounded-full bg-preenchimento text-destaque"
        >
          <Icone nome="ajustes" />
        </Link>
      </header>
      <div className="grid gap-4">{children}</div>
    </main>
  )
}
