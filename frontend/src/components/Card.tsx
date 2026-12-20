import type { ReactNode } from 'react'

interface Props {
  title?: string
  aside?: ReactNode
  children: ReactNode
}

export function Card({ title, aside, children }: Props) {
  return (
    <section className="rounded-card bg-card p-5 shadow-card">
      {title && (
        <div className="mb-3 flex items-start justify-between gap-3">
          <h2 className="text-title">{title}</h2>
          {aside}
        </div>
      )}
      {children}
    </section>
  )
}
