import type { ReactNode } from 'react'
import { Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'

export interface Slice {
  name: string
  value: number
  color: string
  label: string
}

/** Thin donut. The same values must show as text beside it: the chart is decorative. */
export function Donut({ slices, children }: { slices: Slice[]; children: ReactNode }) {
  const visible = slices.filter((f) => f.value > 0)
  return (
    <div className="relative mx-auto size-56">
      <div aria-hidden className="absolute inset-0">
        <ResponsiveContainer>
          <PieChart accessibilityLayer={false}>
            <Pie
              data={visible.map((f) => ({ ...f, fill: f.color }))}
              dataKey="value"
              nameKey="name"
              innerRadius="82%"
              outerRadius="100%"
              startAngle={90}
              endAngle={-270}
              stroke="var(--ui-card)"
              strokeWidth={visible.length > 1 ? 2 : 0}
              isAnimationActive={false}
            />
            <Tooltip
              isAnimationActive={false}
              wrapperStyle={{ zIndex: 10 }}
              content={({ payload }) => {
                const slice = payload?.[0]?.payload as Slice | undefined
                return slice ? (
                  <div className="rounded-xl bg-elevated px-3 py-2 text-caption text-foreground shadow-lg">
                    <strong>{slice.label}</strong> {slice.name}
                  </div>
                ) : null
              }}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
      <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
        {children}
      </div>
    </div>
  )
}
