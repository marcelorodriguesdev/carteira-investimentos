import type { Categoria } from '../api/categorias'
import type { DadosVisaoGeral } from '../api/visaoGeral'
import { corCss } from '../lib/cores'
import { descreverDesvio, formatarPercentual } from '../lib/formato'
import { mostrarValor, useMoeda } from '../lib/moeda'
import { Card } from './Card'
import { Ponto } from './Ponto'
import { Rosca } from './Rosca'

/** Rosca com a carteira de hoje e, abaixo, cada categoria contra a própria meta. */
export function CarteiraEMetas({ dados, categorias }: { dados: DadosVisaoGeral; categorias: Categoria[] }) {
  const { moeda } = useMoeda()
  const linhas = dados.categorias.flatMap((d) => {
    const categoria = categorias.find((c) => c.id === d.categoria_id)
    return categoria ? [{ ...d, categoria }] : []
  })

  return (
    <Card titulo="Carteira e metas">
      <Rosca
        fatias={linhas.map(({ categoria, percentual }) => ({
          nome: categoria.nome,
          valor: Number(percentual ?? 0),
          cor: corCss(categoria.cor),
          rotulo: formatarPercentual(percentual ?? '0', 1),
        }))}
      >
        <span className="text-nota text-secundario">Carteira atual</span>
        <span className="text-titulo tabular-nums">{mostrarValor(dados.total, moeda)}</span>
      </Rosca>
      <ul className="mt-6 grid gap-5">
        {linhas.map(({ categoria, percentual, meta, desvio, total }) => (
          <li key={categoria.id}>
            <div className="flex items-baseline gap-2.5">
              <Ponto cor={categoria.cor} />
              <span className="flex-1 font-medium">{categoria.nome}</span>
              <span className="font-medium tabular-nums">{formatarPercentual(percentual ?? '0', 1)}</span>
            </div>
            <div aria-hidden className="relative my-2 h-2 rounded-full bg-preenchimento">
              <div
                className="h-full rounded-full"
                style={{ width: `${Math.min(100, Number(percentual ?? 0))}%`, background: corCss(categoria.cor) }}
              />
              <div
                className="absolute -inset-y-1 w-0.5 -translate-x-1/2 rounded-full bg-texto"
                style={{ left: `clamp(1px, ${Number(meta)}%, calc(100% - 1px))` }}
              />
            </div>
            <div className="flex justify-between gap-3 text-nota text-secundario tabular-nums">
              <span>
                Meta {formatarPercentual(meta)}
                {desvio !== null && ` · ${descreverDesvio(desvio).replace(' da meta', '')}`}
              </span>
              <span>{mostrarValor(total, moeda)}</span>
            </div>
          </li>
        ))}
      </ul>
      <p className="mt-4 text-nota text-secundario">O traço em cada barra marca a meta.</p>
    </Card>
  )
}
