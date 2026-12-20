import { type ReactNode, useEffect, useId, useRef } from 'react'

interface Props {
  titulo: string
  aberta: boolean
  aoFechar: () => void
  children: ReactNode
}

/** Usa <dialog>: foco preso, Esc e fundo inerte vêm do navegador. */
export function Sheet({ titulo, aberta, aoFechar, children }: Props) {
  const ref = useRef<HTMLDialogElement>(null)
  const idTitulo = useId()

  useEffect(() => {
    const dialogo = ref.current
    if (!dialogo || !aberta) return
    dialogo.showModal()
    document.documentElement.style.overflow = 'hidden'
    return () => {
      dialogo.close()
      document.documentElement.style.overflow = ''
    }
  }, [aberta])

  return (
    <dialog
      ref={ref}
      className="folha"
      aria-labelledby={idTitulo}
      onCancel={(e) => {
        e.preventDefault()
        aoFechar()
      }}
      onClick={(e) => e.target === e.currentTarget && aoFechar()}
    >
      <div className="px-5 pb-[max(1.25rem,env(safe-area-inset-bottom))]">
        <header className="sticky top-0 z-10 flex min-h-16 items-center justify-between gap-4 bg-elevado">
          <h2 id={idTitulo} className="text-titulo">
            {titulo}
          </h2>
          <button type="button" onClick={aoFechar} className="min-h-11 px-2 font-medium text-destaque">
            Fechar
          </button>
        </header>
        {children}
      </div>
    </dialog>
  )
}
