/** Metas em centésimos de ponto percentual (35% = 3500), para somar sem erro de float. */
export const TOTAL = 10_000
const PONTO = 100

/** Mantém a meta `fixa` e redistribui o restante entre as outras, na proporção atual. */
export function ajustarRestante(metas: readonly number[], fixa: number): number[] {
  const outras = metas.map((_, i) => i).filter((i) => i !== fixa)
  const restante = TOTAL - metas[fixa]!
  const soma = outras.reduce((total, i) => total + metas[i]!, 0)
  const ideais = outras.map((i) => ({
    i,
    valor: soma ? (restante * metas[i]!) / soma : restante / outras.length,
  }))

  const resultado = [...metas]
  let sobra = restante
  for (const { i, valor } of ideais) {
    resultado[i] = Math.floor(valor / PONTO) * PONTO
    sobra -= resultado[i]!
  }
  // Os pontos que sobram do arredondamento vão para quem perdeu mais.
  ideais.sort((a, b) => (b.valor % PONTO) - (a.valor % PONTO))
  for (const { i } of ideais) {
    const parte = Math.min(PONTO, sobra)
    resultado[i]! += parte
    sobra -= parte
  }
  return resultado
}
