import type { ButtonHTMLAttributes } from 'react'

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variante?: 'principal' | 'secundario'
}

const ESTILOS = {
  principal: 'bg-botao text-white',
  secundario: 'bg-preenchimento text-texto',
}

export function Botao({ variante = 'principal', className = '', ...props }: Props) {
  return (
    <button
      type="button"
      className={`min-h-12 rounded-2xl px-5 font-semibold transition duration-200 ease-mola active:scale-[0.98] disabled:opacity-40 ${ESTILOS[variante]} ${className}`}
      {...props}
    />
  )
}
