import { useState } from 'react'

export type Tema = 'auto' | 'claro' | 'escuro'

function temaAtual(): Tema {
  const tema = document.documentElement.dataset.tema
  return tema === 'claro' || tema === 'escuro' ? tema : 'auto'
}

export function useTema() {
  const [tema, setTema] = useState(temaAtual)

  function mudar(novo: Tema) {
    if (novo === 'auto') delete document.documentElement.dataset.tema
    else document.documentElement.dataset.tema = novo
    try {
      localStorage.setItem('tema', novo)
    } catch {
      // Sem armazenamento, o tema vale só até recarregar.
    }
    setTema(novo)
  }

  return [tema, mudar] as const
}
