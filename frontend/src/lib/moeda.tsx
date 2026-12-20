import { createContext, type ReactNode, useContext, useState } from 'react'
import type { Valor } from '../api/carteira'
import { formatarDinheiro, type Moeda } from './formato'

const Contexto = createContext<{ moeda: Moeda; mudar: (moeda: Moeda) => void } | null>(null)

/** Moeda dos totais e gráficos, lembrada entre visitas. */
export function ProvedorMoeda({ children }: { children: ReactNode }) {
  const [moeda, setMoeda] = useState<Moeda>(() => {
    try {
      return localStorage.getItem('moeda') === 'USD' ? 'USD' : 'BRL'
    } catch {
      return 'BRL'
    }
  })
  function mudar(nova: Moeda) {
    try {
      localStorage.setItem('moeda', nova)
    } catch {
      // Sem armazenamento, a escolha vale só até recarregar.
    }
    setMoeda(nova)
  }
  return <Contexto value={{ moeda, mudar }}>{children}</Contexto>
}

export function useMoeda() {
  const contexto = useContext(Contexto)
  if (!contexto) throw new Error('useMoeda precisa do ProvedorMoeda')
  return contexto
}

export const outra = (moeda: Moeda): Moeda => (moeda === 'BRL' ? 'USD' : 'BRL')

export function mostrarValor(valor: Valor, moeda: Moeda) {
  const numero = moeda === 'BRL' ? valor.brl : valor.usd
  return numero === null ? '—' : formatarDinheiro(numero, moeda)
}
