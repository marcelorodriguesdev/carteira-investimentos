export const COLORS = ['blue', 'orange', 'purple', 'green', 'pink', 'teal', 'red', 'gray'] as const
export type Color = (typeof COLORS)[number]

export const colorCss = (color: Color) => `var(--ui-${color})`
