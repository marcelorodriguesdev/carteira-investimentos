import { type ReactNode, useEffect, useId, useRef } from 'react'

interface Props {
  title: string
  open: boolean
  onClose: () => void
  children: ReactNode
}

/** Uses <dialog>: trapped focus, Esc and an inert background come from the browser. */
export function Sheet({ title, open, onClose, children }: Props) {
  const ref = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  // Only closes if the press also started on the backdrop, not when selecting text and releasing outside.
  const startedOnBackdrop = useRef(false)

  useEffect(() => {
    const dialog = ref.current
    if (!dialog || !open) return
    dialog.showModal()
    // The dialog keeps its scroll between openings; each one starts at the top.
    dialog.scrollTop = 0
    // The browser would focus "Fechar"; better the marked field or the title.
    const goal = dialog.querySelector<HTMLElement>('[data-foco]') ?? dialog.querySelector('h2')
    goal?.focus()
    document.documentElement.style.overflow = 'hidden'
    return () => {
      dialog.close()
      document.documentElement.style.overflow = ''
    }
  }, [open])

  return (
    <dialog
      ref={ref}
      className="sheet"
      aria-labelledby={titleId}
      onCancel={(e) => {
        e.preventDefault()
        onClose()
      }}
      onPointerDown={(e) => {
        startedOnBackdrop.current = e.target === e.currentTarget
      }}
      onClick={(e) => e.target === e.currentTarget && startedOnBackdrop.current && onClose()}
    >
      <div className="px-5 pb-[max(1.25rem,env(safe-area-inset-bottom))]">
        <header className="sticky top-0 z-10 flex min-h-16 items-center justify-between gap-4 bg-elevated">
          <h2 id={titleId} tabIndex={-1} className="min-w-0 text-title break-words outline-none">
            {title}
          </h2>
          <button type="button" onClick={onClose} className="min-h-11 px-2 font-medium text-accent">
            Fechar
          </button>
        </header>
        {children}
      </div>
    </dialog>
  )
}
