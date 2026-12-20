import { useState } from 'react'
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { PontoEvolucao } from '../api/visaoGeral'
import { diaCurto, diaLongo, filtrarPeriodo, lerDia, type Periodo } from '../lib/datas'
import { formatarDinheiro } from '../lib/formato'
import { useMoeda } from '../lib/moeda'
import { Card } from './Card'
import { Segmented } from './Segmented'

const PERIODOS: { valor: Periodo; texto: string }[] = [
  { valor: '1M', texto: '1M' },
  { valor: '6M', texto: '6M' },
  { valor: '1A', texto: '1A' },
  { valor: 'tudo', texto: 'Tudo' },
]

const compacto = new Intl.NumberFormat('pt-BR', { notation: 'compact', maximumFractionDigits: 1 })

export function GraficoEvolucao({ evolucao }: { evolucao: PontoEvolucao[] }) {
  const { moeda } = useMoeda()
  const [periodo, setPeriodo] = useState<Periodo>('1M')
  const pontos = filtrarPeriodo(evolucao, periodo).map((p) => {
    const texto = moeda === 'BRL' ? p.brl : p.usd
    // Number só posiciona o ponto; o valor exibido vem do texto exato.
    return { quando: lerDia(p.data).getTime(), valor: Number(texto), texto }
  })
  const primeiro = pontos[0]
  const ultimo = pontos.at(-1)

  return (
    <Card titulo="Evolução do patrimônio">
      <Segmented rotulo="Período" opcoes={PERIODOS} valor={periodo} aoMudar={setPeriodo} />
      {primeiro && ultimo && pontos.length > 1 ? (
        <>
          <div
            role="img"
            aria-label={`De ${formatarDinheiro(primeiro.texto, moeda)} em ${diaLongo(new Date(primeiro.quando))} para ${formatarDinheiro(ultimo.texto, moeda)} em ${diaLongo(new Date(ultimo.quando))}`}
            className="mt-4 h-52"
          >
            <ResponsiveContainer>
              <LineChart data={pontos} accessibilityLayer={false} margin={{ top: 8, right: 8, bottom: 0, left: 8 }}>
                <XAxis
                  dataKey="quando"
                  type="number"
                  scale="time"
                  domain={['dataMin', 'dataMax']}
                  ticks={[primeiro.quando, ultimo.quando]}
                  tickFormatter={(t: number) => diaCurto(new Date(t))}
                  interval="preserveStartEnd"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: 'var(--cor-secundario)', fontSize: 12 }}
                />
                <YAxis
                  orientation="right"
                  width={56}
                  tickCount={3}
                  padding={{ bottom: 10 }}
                  domain={['auto', 'auto']}
                  tickFormatter={(v: number) => compacto.format(v)}
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: 'var(--cor-secundario)', fontSize: 12 }}
                />
                <Tooltip
                  isAnimationActive={false}
                  cursor={{ stroke: 'var(--cor-divisor)' }}
                  content={({ payload }) => {
                    const ponto = payload?.[0]?.payload as (typeof pontos)[number] | undefined
                    return ponto ? (
                      <div className="rounded-xl bg-elevado px-3 py-2 text-nota text-texto shadow-lg">
                        <strong className="block">{formatarDinheiro(ponto.texto, moeda)}</strong>
                        {diaLongo(new Date(ponto.quando))}
                      </div>
                    ) : null
                  }}
                />
                <Line
                  dataKey="valor"
                  type="monotone"
                  stroke="var(--cor-azul)"
                  strokeWidth={2}
                  strokeLinecap="round"
                  dot={false}
                  activeDot={{ r: 5, stroke: 'var(--cor-cartao)', strokeWidth: 2 }}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <details className="mt-2">
            <summary className="flex min-h-11 cursor-pointer items-center text-nota font-medium text-destaque">
              Ver em tabela
            </summary>
            <div className="max-h-64 overflow-y-auto">
              <table className="w-full text-nota tabular-nums">
                <thead className="sr-only">
                  <tr>
                    <th>Dia</th>
                    <th>Patrimônio</th>
                  </tr>
                </thead>
                <tbody>
                  {pontos.toReversed().map((p) => (
                    <tr key={p.quando} className="border-t border-divisor">
                      <td className="py-2">{diaLongo(new Date(p.quando))}</td>
                      <td className="py-2 text-right">{formatarDinheiro(p.texto, moeda)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      ) : (
        <p className="px-4 py-10 text-center text-secundario">
          {evolucao.length > 1
            ? 'Há menos de dois dias registrados neste período.'
            : 'O app registra seu patrimônio uma vez por dia. A linha aparece a partir do segundo dia.'}
        </p>
      )}
    </Card>
  )
}
