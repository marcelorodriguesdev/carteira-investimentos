import type { ButtonHTMLAttributes } from 'react'

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary'
}

const STYLES = {
  primary: 'bg-button text-white',
  secondary: 'bg-fill text-foreground',
}

export function Button({ variant = 'primary', className = '', ...props }: Props) {
  return (
    <button
      type="button"
      className={`min-h-12 rounded-2xl px-5 font-semibold transition duration-200 ease-spring active:scale-[0.98] disabled:opacity-40 ${STYLES[variant]} ${className}`}
      {...props}
    />
  )
}
