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
  // Só fecha se o toque também começou no fundo, não ao selecionar texto e soltar fora.
  const iniciouNoFundo = useRef(false)

  useEffect(() => {
    const dialogo = ref.current
    if (!dialogo || !aberta) return
    dialogo.showModal()
    // O navegador focaria "Fechar"; melhor o campo marcado ou o título.
    const alvo = dialogo.querySelector<HTMLElement>('[data-foco]') ?? dialogo.querySelector('h2')
    alvo?.focus()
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
      onPointerDown={(e) => {
        iniciouNoFundo.current = e.target === e.currentTarget
      }}
      onClick={(e) => e.target === e.currentTarget && iniciouNoFundo.current && aoFechar()}
    >
      <div className="px-5 pb-[max(1.25rem,env(safe-area-inset-bottom))]">
        <header className="sticky top-0 z-10 flex min-h-16 items-center justify-between gap-4 bg-elevado">
          <h2 id={idTitulo} tabIndex={-1} className="min-w-0 text-titulo break-words outline-none">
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
