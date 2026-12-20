import Decimal from 'decimal.js'
import type { DadosVisaoGeral, Variacao } from '../api/visaoGeral'
import { diaCurto, diaLongo, lerDia } from '../lib/datas'
import { dinheiroComSinal, type Moeda, percentualComSinal } from '../lib/formato'
import { useMoeda } from '../lib/moeda'

const na = (valor: { brl: string | null; usd: string | null }, moeda: Moeda) => (moeda === 'BRL' ? valor.brl : valor.usd)

function ontem() {
  const data = new Date()
  data.setDate(data.getDate() - 1)
  return diaLongo(data)
}

/** "Hoje" só quando a comparação é mesmo com ontem; senão, diz desde quando. */
function rotuloDia({ desde }: Variacao) {
  if (!desde) return 'Hoje'
  const data = lerDia(desde)
  const rotulo = diaLongo(data)
  return rotulo === ontem() || rotulo === diaLongo(new Date()) ? 'Hoje' : `Desde ${diaCurto(data)}`
}

export function Rendimentos({ variacoes }: { variacoes: DadosVisaoGeral['variacoes'] }) {
  const { moeda } = useMoeda()
  const inicio = variacoes.inicio.desde
  const linhas: [string, Variacao, string?][] = [
    [rotuloDia(variacoes.dia), variacoes.dia],
    ['Neste mês', variacoes.mes],
    ['Desde o início', variacoes.inicio, inicio ? `${diaLongo(lerDia(inicio))}` : undefined],
  ]
  return (
    <div className="mt-4 border-t border-divisor pt-3">
      <h2 className="font-semibold">Rendimento</h2>
      <p className="text-nota text-secundario">Sem contar o dinheiro que entrou ou saiu</p>
      <ul className="mt-1 divide-y divide-divisor">
        {linhas.map(([rotulo, variacao, nota]) => {
          const rendimento = na(variacao.rendimento, moeda)
          const percentual = na(variacao.percentual, moeda)
          const crescimento = na(variacao.crescimento, moeda)
          const sinal = rendimento === null ? 0 : new Decimal(rendimento).cmp(0)
          return (
            <li key={rotulo} className="grid grid-cols-[1fr_auto] gap-x-3 py-2.5">
              <span>{rotulo}</span>
              <span
                className={`text-right font-medium tabular-nums ${sinal > 0 ? 'text-sucesso' : sinal < 0 ? 'text-erro' : ''}`}
              >
                {rendimento === null ? '—' : dinheiroComSinal(rendimento, moeda)}
              </span>
              <span className="text-nota text-secundario tabular-nums">
                {nota && <span className="block">{nota}</span>}
                {crescimento !== null &&
                  crescimento !== rendimento &&
                  `Com entradas e saídas: ${dinheiroComSinal(crescimento, moeda)}`}
              </span>
              <span className="text-right text-nota text-secundario tabular-nums">
                {percentual !== null && percentualComSinal(percentual)}
              </span>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
