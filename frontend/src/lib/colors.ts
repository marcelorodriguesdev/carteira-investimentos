export const COLORS = ['blue', 'orange', 'purple', 'green', 'pink', 'teal', 'red', 'gray', 'yellow'] as const
export type Color = (typeof COLORS)[number]

export const colorCss = (color: Color) => `var(--ui-${color})`

/** Names shown in the color picker. */
export const COLOR_NAMES: Record<Color, string> = {
  blue: 'Azul',
  orange: 'Laranja',
  purple: 'Roxo',
  green: 'Verde',
  pink: 'Rosa',
  teal: 'Turquesa',
  red: 'Vermelho',
  gray: 'Cinza',
  yellow: 'Amarelo',
}
