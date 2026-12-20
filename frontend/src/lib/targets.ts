/** Targets in hundredths of a percentage point (35% = 3500), to add up without float errors. */
export const TOTAL = 10_000
const DOT = 100

/** Keeps the `fixed` target and spreads the rest among the others, in their current proportion. */
export function fillRemainder(targets: readonly number[], fixed: number): number[] {
  const others = targets.map((_, i) => i).filter((i) => i !== fixed)
  const remaining = TOTAL - targets[fixed]!
  const totalSum = others.reduce((total, i) => total + targets[i]!, 0)
  const ideal = others.map((i) => ({
    i,
    value: totalSum ? (remaining * targets[i]!) / totalSum : remaining / others.length,
  }))

  const result = [...targets]
  let leftover = remaining
  for (const { i, value } of ideal) {
    result[i] = Math.floor(value / DOT) * DOT
    leftover -= result[i]!
  }
  // The points left over from rounding go to whoever lost the most.
  ideal.sort((a, b) => (b.value % DOT) - (a.value % DOT))
  for (const { i } of ideal) {
    const part = Math.min(DOT, leftover)
    result[i]! += part
    leftover -= part
  }
  return result
}
