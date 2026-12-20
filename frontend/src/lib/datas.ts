/** Datas sem hora ("2026-03-10") lidas ao meio-dia local, para o fuso não trocar o dia. */
export const lerDia = (dia: string) => new Date(`${dia}T12:00:00`)

const curta = new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'short' })
const longa = new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'short', year: 'numeric' })

export const diaCurto = (data: Date) => curta.format(data)
export const diaLongo = (data: Date) => longa.format(data)

export type Periodo = '1M' | '6M' | '1A' | 'tudo'
const MESES = { '1M': 1, '6M': 6, '1A': 12 }

export function filtrarPeriodo<T extends { data: string }>(pontos: T[], periodo: Periodo, hoje = new Date()): T[] {
  if (periodo === 'tudo') return pontos
  const inicio = new Date(hoje.getFullYear(), hoje.getMonth() - MESES[periodo], 1)
  // Em 31 de março, um mês atrás é o último dia de fevereiro.
  const ultimoDia = new Date(inicio.getFullYear(), inicio.getMonth() + 1, 0).getDate()
  inicio.setDate(Math.min(hoje.getDate(), ultimoDia))
  return pontos.filter((p) => lerDia(p.data) >= inicio)
}
