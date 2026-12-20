import { type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes, useId } from 'react'

interface Comum {
  rotulo: string
  ajuda?: string
  erro?: string | null
}

type PropsTexto = Comum & Omit<InputHTMLAttributes<HTMLInputElement>, 'id'> & { 'data-foco'?: boolean }
type PropsSelecao = Comum & Omit<SelectHTMLAttributes<HTMLSelectElement>, 'id'> & { children: ReactNode }

function Moldura({ id, rotulo, ajuda, erro, children }: Comum & { id: string; children: ReactNode }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-nota font-medium text-secundario">
        {rotulo}
      </label>
      {children}
      {(erro || ajuda) && (
        <p id={`${id}-nota`} className={`mt-1.5 text-nota ${erro ? 'text-erro' : 'text-secundario'}`}>
          {erro || ajuda}
        </p>
      )}
    </div>
  )
}

function atributos(id: string, { erro, ajuda }: Comum) {
  return {
    id,
    'aria-invalid': erro ? true : undefined,
    'aria-describedby': erro || ajuda ? `${id}-nota` : undefined,
  }
}

export function Campo({ rotulo, ajuda, erro, ...props }: PropsTexto) {
  const id = useId()
  return (
    <Moldura {...{ id, rotulo, ajuda, erro }}>
      <input type="text" autoComplete="off" className="campo" {...atributos(id, { rotulo, ajuda, erro })} {...props} />
    </Moldura>
  )
}

export function Selecao({ rotulo, ajuda, erro, children, ...props }: PropsSelecao) {
  const id = useId()
  return (
    <Moldura {...{ id, rotulo, ajuda, erro }}>
      <select className="campo" {...atributos(id, { rotulo, ajuda, erro })} {...props}>
        {children}
      </select>
    </Moldura>
  )
}
