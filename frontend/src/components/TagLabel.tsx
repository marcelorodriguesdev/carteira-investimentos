import type { Tag } from '../api/assets'
import { Dot } from './Dot'

export function TagLabel({ tag }: { tag: Tag }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-fill px-2.5 py-0.5 text-caption">
      <Dot color={tag.color} />
      {tag.name}
    </span>
  )
}
