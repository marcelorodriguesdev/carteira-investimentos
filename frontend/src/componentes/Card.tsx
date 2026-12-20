import type { ReactNode } from 'react'

interface Props {
  titulo?: string
  lateral?: ReactNode
  children: ReactNode
}

export function Card({ titulo, lateral, children }: Props) {
  return (
    <section className="rounded-cartao bg-cartao p-5 shadow-cartao">
      {titulo && (
        <div className="mb-3 flex items-start justify-between gap-3">
          <h2 className="text-titulo">{titulo}</h2>
          {lateral}
        </div>
      )}
      {children}
    </section>
  )
}
