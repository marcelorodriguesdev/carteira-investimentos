import Decimal from 'decimal.js'
import { type CSSProperties, useState } from 'react'
import { type Categoria, useCategorias, useSalvarMetas } from '../api/categorias'
import { Botao } from '../componentes/Botao'
import { Card } from '../componentes/Card'
import { Estado, MensagemErro } from '../componentes/Estado'
import { Ponto } from '../componentes/Ponto'
import { Rosca } from '../componentes/Rosca'
import { Tela } from '../componentes/Tela'
import { corCss } from '../lib/cores'
import { formatarPercentual } from '../lib/formato'
import { ajustarRestante, TOTAL } from '../lib/metas'

const paraTexto = (centesimos: number) => new Decimal(centesimos).div(100).toFixed()
const mostrar = (centesimos: number) => formatarPercentual(paraTexto(centesimos))

export function Metas() {
  const { data, error, refetch } = useCategorias()
  return (
    <Tela titulo="Metas">
      {data ? (
        <Editor categorias={data} />
      ) : (
        <Card>
          <Estado erro={error} tentar={refetch} />
        </Card>
      )}
    </Tela>
  )
}

function Editor({ categorias }: { categorias: Categoria[] }) {
  const salvas = categorias.map((c) => new Decimal(c.meta_percentual).times(100).toNumber())
  const [rascunho, setRascunho] = useState<{ metas: number[]; ultima: number } | null>(null)
  const salvar = useSalvarMetas()

  const metas = rascunho?.metas ?? salvas
  const soma = metas.reduce((a, b) => a + b, 0)
  const falta = TOTAL - soma
  const mudou = metas.some((m, i) => m !== salvas[i])

  function mudar(novas: number[], ultima: number) {
    salvar.reset()
    setRascunho({ metas: novas, ultima })
  }

  function confirmar() {
    salvar.mutate(
      categorias.map((c, i) => ({ categoria_id: c.id, meta_percentual: paraTexto(metas[i]!) })),
      { onSuccess: () => setRascunho(null) },
    )
  }

  return (
    <>
      <Card>
        <Rosca
          fatias={[
            ...categorias.map((c, i) => ({
              nome: c.nome,
              valor: metas[i]!,
              cor: corCss(c.cor),
              rotulo: mostrar(metas[i]!),
            })),
            { nome: 'a distribuir', valor: Math.max(0, falta), cor: 'var(--cor-preenchimento)', rotulo: mostrar(falta) },
          ]}
        >
          <span className="text-nota text-secundario">Total</span>
          <span className={`text-titulo-grande tabular-nums ${falta ? 'text-erro' : ''}`}>{mostrar(soma)}</span>
        </Rosca>
      </Card>

      <Card>
        <ul className="grid gap-4">
          {categorias.map((categoria, i) => (
            <li key={categoria.id}>
              <label htmlFor={`meta-${categoria.id}`} className="flex items-center gap-3">
                <Ponto cor={categoria.cor} />
                <span className="flex-1 font-medium">{categoria.nome}</span>
                <span className="text-titulo tabular-nums">{mostrar(metas[i]!)}</span>
              </label>
              <input
                id={`meta-${categoria.id}`}
                type="range"
                className="deslizante"
                min={0}
                max={100}
                step={1}
                value={metas[i]! / 100}
                disabled={salvar.isPending}
                aria-valuetext={mostrar(metas[i]!)}
                style={
                  {
                    '--cor-marca': corCss(categoria.cor),
                    '--preenchido': `${metas[i]! / 100}%`,
                  } as CSSProperties
                }
                onChange={(e) =>
                  mudar(
                    metas.map((m, j) => (j === i ? e.target.valueAsNumber * 100 : m)),
                    i,
                  )
                }
              />
            </li>
          ))}
        </ul>
      </Card>

      <div className="grid gap-3">
        <div role="status" className="min-h-6 text-center text-nota font-medium">
          {falta !== 0 && (
            <span className="text-erro">
              {falta > 0 ? `Faltam ${mostrar(falta)}` : `Passou ${mostrar(-falta)}`}. As metas precisam somar 100%.
            </span>
          )}
          {salvar.isSuccess && !mudou && <span className="text-sucesso">✓ Metas salvas</span>}
        </div>
        <MensagemErro erro={salvar.error} />
        {falta !== 0 && rascunho && (
          <Botao
            variante="secundario"
            onClick={() => mudar(ajustarRestante(metas, rascunho.ultima), rascunho.ultima)}
          >
            Manter {categorias[rascunho.ultima]!.nome} e ajustar as outras
          </Botao>
        )}
        <Botao disabled={falta !== 0 || !mudou || salvar.isPending} onClick={confirmar}>
          {salvar.isPending ? 'Salvando…' : 'Salvar'}
        </Botao>
      </div>
    </>
  )
}
