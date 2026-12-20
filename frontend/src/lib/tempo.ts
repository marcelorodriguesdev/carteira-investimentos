import { useEffect, useState } from 'react'

const formatoDia = new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'short', year: 'numeric' })

/** "agora", "há 5 min", "há 3 h" ou a data. */
export function haQuanto(iso: string, agora: number) {
  const minutos = Math.max(0, Math.floor((agora - Date.parse(iso)) / 60_000))
  if (minutos < 1) return 'agora'
  if (minutos < 60) return `há ${minutos} min`
  if (minutos < 24 * 60) return `há ${Math.floor(minutos / 60)} h`
  return `em ${formatoDia.format(new Date(iso))}`
}

/** Hora atual, renovada a cada meio minuto para os textos relativos não congelarem. */
export function useAgora() {
  const [agora, setAgora] = useState(Date.now)
  useEffect(() => {
    const relogio = setInterval(() => setAgora(Date.now()), 30_000)
    return () => clearInterval(relogio)
  }, [])
  return agora
}
