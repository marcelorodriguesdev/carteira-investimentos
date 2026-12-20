import type { ReactNode } from 'react'

interface Props {
  titulo?: string
  children: ReactNode
}

export function Card({ titulo, children }: Props) {
  return (
    <section className="rounded-cartao bg-cartao p-5 shadow-cartao">
      {titulo && <h2 className="mb-3 text-titulo">{titulo}</h2>}
      {children}
    </section>
  )
}
