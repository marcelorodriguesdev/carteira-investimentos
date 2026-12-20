/** Dates without time ("2026-03-10") read at local noon, so the timezone does not shift the day. */
export const parseDay = (day: string) => new Date(`${day}T12:00:00`)

const short = new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'short' })
const long = new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'short', year: 'numeric' })

export const shortDay = (data: Date) => short.format(data)
export const longDay = (data: Date) => long.format(data)

export type Period = '1M' | '6M' | '1A' | 'tudo'
const MONTHS = { '1M': 1, '6M': 6, '1A': 12 }

export function filterPeriod<T extends { data: string }>(points: T[], period: Period, today = new Date()): T[] {
  if (period === 'tudo') return points
  const start = new Date(today.getFullYear(), today.getMonth() - MONTHS[period], 1)
  // On March 31, one month ago is the last day of February.
  const lastDay = new Date(start.getFullYear(), start.getMonth() + 1, 0).getDate()
  start.setDate(Math.min(today.getDate(), lastDay))
  return points.filter((p) => parseDay(p.data) >= start)
}
