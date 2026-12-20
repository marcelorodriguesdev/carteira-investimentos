import { type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes, useId } from 'react'

interface Common {
  label: string
  hint?: string
  error?: string | null
}

type TextProps = Common & Omit<InputHTMLAttributes<HTMLInputElement>, 'id'> & { 'data-foco'?: boolean }
type SelectProps = Common & Omit<SelectHTMLAttributes<HTMLSelectElement>, 'id'> & { children: ReactNode }

function Frame({ id, label, hint, error, children }: Common & { id: string; children: ReactNode }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-caption font-medium text-secondary">
        {label}
      </label>
      {children}
      {(error || hint) && (
        <p id={`${id}-nota`} className={`mt-1.5 text-caption ${error ? 'text-danger' : 'text-secondary'}`}>
          {error || hint}
        </p>
      )}
    </div>
  )
}

function attributes(id: string, { error, hint }: Common) {
  return {
    id,
    'aria-invalid': error ? true : undefined,
    'aria-describedby': error || hint ? `${id}-nota` : undefined,
  }
}

export function Field({ label, hint, error, ...props }: TextProps) {
  const id = useId()
  return (
    <Frame {...{ id, label, hint, error }}>
      <input type="text" autoComplete="off" className="field" {...attributes(id, { label, hint, error })} {...props} />
    </Frame>
  )
}

export function Select({ label, hint, error, children, ...props }: SelectProps) {
  const id = useId()
  return (
    <Frame {...{ id, label, hint, error }}>
      <select className="field" {...attributes(id, { label, hint, error })} {...props}>
        {children}
      </select>
    </Frame>
  )
}
