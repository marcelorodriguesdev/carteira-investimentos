import type { ReactNode } from 'react'
import { Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'

export interface Fatia {
  nome: string
  valor: number
  cor: string
  rotulo: string
}

/** Rosca fina. Os mesmos valores precisam aparecer em texto ao lado: o gráfico é decorativo. */
export function Rosca({ fatias, children }: { fatias: Fatia[]; children: ReactNode }) {
  const visiveis = fatias.filter((f) => f.valor > 0)
  return (
    <div className="relative mx-auto size-56">
      <div aria-hidden className="absolute inset-0">
        <ResponsiveContainer>
          <PieChart accessibilityLayer={false}>
            <Pie
              data={visiveis.map((f) => ({ ...f, fill: f.cor }))}
              dataKey="valor"
              nameKey="nome"
              innerRadius="82%"
              outerRadius="100%"
              startAngle={90}
              endAngle={-270}
              stroke="var(--cor-cartao)"
              strokeWidth={visiveis.length > 1 ? 2 : 0}
              isAnimationActive={false}
            />
            <Tooltip
              isAnimationActive={false}
              wrapperStyle={{ zIndex: 10 }}
              content={({ payload }) => {
                const fatia = payload?.[0]?.payload as Fatia | undefined
                return fatia ? (
                  <div className="rounded-xl bg-elevado px-3 py-2 text-nota text-texto shadow-lg">
                    <strong>{fatia.rotulo}</strong> {fatia.nome}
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
