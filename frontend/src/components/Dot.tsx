import { type Color, colorCss } from '../lib/colors'

export function Dot({ color }: { color: Color }) {
  return <span aria-hidden className="inline-block size-3 shrink-0 rounded-full" style={{ background: colorCss(color) }} />
}
