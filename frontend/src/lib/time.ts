import { useEffect, useState } from 'react'

const dayFormat = new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'short', year: 'numeric' })

/** "agora", "há 5 min", "há 3 h" or the date. */
export function timeAgo(iso: string, now: number) {
  const minutos = Math.max(0, Math.floor((now - Date.parse(iso)) / 60_000))
  if (minutos < 1) return 'agora'
  if (minutos < 60) return `há ${minutos} min`
  if (minutos < 24 * 60) return `há ${Math.floor(minutos / 60)} h`
  return `em ${dayFormat.format(new Date(iso))}`
}

/** Current time, renewed every half minute so relative texts do not freeze. */
export function useNow() {
  const [now, setNow] = useState(Date.now)
  useEffect(() => {
    const clock = setInterval(() => setNow(Date.now()), 30_000)
    return () => clearInterval(clock)
  }, [])
  return now
}
