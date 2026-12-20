import { type ReactNode, useState } from 'react'
import Decimal from 'decimal.js'
import { useTags } from '../api/ativos'
import { type Linha, useCarteira } from '../api/carteira'
import { useCategorias } from '../api/categorias'
import { Botao } from '../componentes/Botao'
import { Card } from '../componentes/Card'
import { Estado } from '../componentes/Estado'
import { FormAtivo } from '../componentes/FormAtivo'
import { FormValor } from '../componentes/FormValor'
import { Icone } from '../componentes/Icone'
import { LinhaAtivo } from '../componentes/LinhaAtivo'
import { Ponto } from '../componentes/Ponto'
import { ResumoCarteira } from '../componentes/ResumoCarteira'
import { Sheet } from '../componentes/Sheet'
import { Tela } from '../componentes/Tela'
import { formatarPercentual } from '../lib/formato'
import { mostrarValor, useMoeda } from '../lib/moeda'
import { useAgora } from '../lib/tempo'

type Folha = { tipo: 'novo' } | { tipo: 'editar' | 'valor'; ativoId: number }

function Filtro({ ativo, aoTocar, children }: { ativo: boolean; aoTocar: () => void; children: ReactNode }) {
  return (
    <button
      type="button"
      aria-pressed={ativo}
      onClick={aoTocar}
      className={`flex min-h-11 shrink-0 items-center gap-2 rounded-full px-4 text-[0.9375rem] font-medium ${
        ativo ? 'bg-botao text-white' : 'bg-preenchimento'
      }`}
    >
      {children}
    </button>
  )
}

/** Maior valor primeiro; ativos sem valor conhecido ou sem posição no fim. */
function porValor(a: Linha, b: Linha) {
  const valor = ({ valor }: Linha) => new Decimal(valor?.brl ?? valor?.usd ?? 0)
  return valor(b).cmp(valor(a))
}

export function Carteira() {
  const categorias = useCategorias()
  const carteira = useCarteira()
  const { moeda } = useMoeda()
  const agora = useAgora()
  const tags = useTags()
  const [categoriaId, setCategoriaId] = useState<number | null>(null)
  const [tagId, setTagId] = useState<number | null>(null)
  // A folha guarda o conteúdo ao fechar, para ele não sumir no meio da animação.
  const [folha, setFolha] = useState<{ conteudo: Folha; aberta: boolean; vez: number } | null>(null)

  const abrir = (conteudo: Folha) => setFolha((f) => ({ conteudo, aberta: true, vez: (f?.vez ?? 0) + 1 }))
  const fechar = () => setFolha((f) => f && { ...f, aberta: false })

  if (!categorias.data || !carteira.data) {
    return (
      <Tela titulo="Carteira" comMoeda>
        <Card>
          <Estado
            erro={categorias.error ?? carteira.error}
            tentar={() => {
              categorias.refetch()
              carteira.refetch()
            }}
          />
        </Card>
      </Tela>
    )
  }

  const tagsEmUso = (tags.data ?? []).filter((t) => t.total_ativos > 0)
  // Uma tag que deixou de ser usada não pode continuar filtrando sem aparecer na tela.
  const tagAtiva = tagsEmUso.some((t) => t.id === tagId) ? tagId : null
  const visiveis = carteira.data.linhas
    .filter(
      ({ ativo }) =>
        (categoriaId === null || ativo.categoria_id === categoriaId) &&
        (tagAtiva === null || ativo.tags.some((t) => t.id === tagAtiva)),
    )
    .sort(porValor)
  const totais = new Map(carteira.data.categorias.map((c) => [c.categoria_id, c]))
  const grupos = categorias.data
    .map((categoria) => ({ categoria, itens: visiveis.filter((l) => l.ativo.categoria_id === categoria.id) }))
    .filter((g) => g.itens.length > 0)

  const conteudo = folha?.conteudo
  const selecionado = conteudo && conteudo.tipo !== 'novo' ? carteira.data.linhas.find((l) => l.ativo.id === conteudo.ativoId)?.ativo : undefined

  return (
    <Tela titulo="Carteira" comMoeda>
      {carteira.data.linhas.length === 0 ? (
        <Card>
          <div className="flex flex-col items-center px-4 py-10 text-center">
            <span className="mb-4 text-destaque">
              <Icone nome="carteira" tamanho={48} />
            </span>
            <h2 className="text-titulo">Comece pelo primeiro ativo</h2>
            <p className="mt-2 mb-6 max-w-sm text-secundario">
              Cadastre o que você já tem ou algo que queira acompanhar.
            </p>
            <Botao onClick={() => abrir({ tipo: 'novo' })}>Adicionar ativo</Botao>
          </div>
        </Card>
      ) : (
        <>
          <ResumoCarteira carteira={carteira.data} />
          <div role="group" aria-label="Filtrar por categoria" className="-mx-4 flex gap-2 overflow-x-auto px-4 py-1">
            <Filtro ativo={categoriaId === null} aoTocar={() => setCategoriaId(null)}>
              Todos
            </Filtro>
            {categorias.data.map((c) => (
              <Filtro key={c.id} ativo={categoriaId === c.id} aoTocar={() => setCategoriaId(c.id)}>
                {c.nome}
              </Filtro>
            ))}
          </div>
          {tagsEmUso.length > 0 && (
            <div role="group" aria-label="Filtrar por tag" className="-mx-4 flex gap-2 overflow-x-auto px-4 py-1">
              {tagsEmUso.map((t) => (
                <Filtro key={t.id} ativo={tagAtiva === t.id} aoTocar={() => setTagId(tagAtiva === t.id ? null : t.id)}>
                  <Ponto cor={t.cor} />
                  {t.nome}
                </Filtro>
              ))}
            </div>
          )}

          {grupos.map(({ categoria, itens }) => (
            <Card
              key={categoria.id}
              titulo={categoria.nome}
              lateral={
                <p className="text-right tabular-nums">
                  <span className="font-semibold">{mostrarValor(totais.get(categoria.id)!.total, moeda)}</span>
                  <span className="block text-nota text-secundario">
                    {formatarPercentual(totais.get(categoria.id)!.percentual ?? '0', 1)} da carteira
                  </span>
                </p>
              }
            >
              <ul className="-mx-2 divide-y divide-divisor">
                {itens.map((linha) => (
                  <li key={linha.ativo.id}>
                    <LinhaAtivo
                      linha={linha}
                      agora={agora}
                      aoTocar={() =>
                        abrir({
                          tipo: linha.ativo.modo_preco === 'manual' ? 'valor' : 'editar',
                          ativoId: linha.ativo.id,
                        })
                      }
                    />
                  </li>
                ))}
              </ul>
            </Card>
          ))}
          {grupos.length === 0 && (
            <Card>
              <p className="py-6 text-center text-secundario">Nenhum ativo com esse filtro.</p>
            </Card>
          )}
          <Botao onClick={() => abrir({ tipo: 'novo' })}>Adicionar ativo</Botao>
        </>
      )}

      <Sheet
        titulo={conteudo?.tipo === 'novo' ? 'Novo ativo' : (selecionado?.nome ?? '')}
        aberta={folha?.aberta ?? false}
        aoFechar={fechar}
      >
        {conteudo?.tipo === 'novo' && (
          <FormAtivo
            key={folha!.vez}
            categorias={categorias.data}
            categoriaInicial={categoriaId ?? undefined}
            aoTerminar={fechar}
          />
        )}
        {conteudo?.tipo === 'editar' && selecionado && (
          <FormAtivo key={folha!.vez} categorias={categorias.data} ativo={selecionado} aoTerminar={fechar} />
        )}
        {conteudo?.tipo === 'valor' && selecionado && (
          <FormValor
            key={folha!.vez}
            ativo={selecionado}
            aoTerminar={fechar}
            aoEditar={() => abrir({ tipo: 'editar', ativoId: selecionado.id })}
          />
        )}
      </Sheet>
    </Tela>
  )
}
