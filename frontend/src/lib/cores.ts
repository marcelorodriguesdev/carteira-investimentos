export const CORES = ['azul', 'laranja', 'roxo', 'verde', 'rosa', 'turquesa', 'vermelho', 'cinza'] as const
export type Cor = (typeof CORES)[number]

export const corCss = (cor: Cor) => `var(--cor-${cor})`
