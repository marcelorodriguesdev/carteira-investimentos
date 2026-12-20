import { type ReactNode, useState } from 'react'
import { type Ativo, useAtivos, useTags } from '../api/ativos'
import { useCategorias } from '../api/categorias'
import { Botao } from '../componentes/Botao'
import { Card } from '../componentes/Card'
import { Estado } from '../componentes/Estado'
import { EtiquetaTag } from '../componentes/EtiquetaTag'
import { FormAtivo } from '../componentes/FormAtivo'
import { FormValor } from '../componentes/FormValor'
import { Icone } from '../componentes/Icone'
import { Ponto } from '../componentes/Ponto'
import { Sheet } from '../componentes/Sheet'
import { Tela } from '../componentes/Tela'
import { formatarDinheiro, formatarQuantidade } from '../lib/formato'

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

function Posicao({ ativo }: { ativo: Ativo }) {
  if (ativo.ativo_em_watchlist) return <span className="text-secundario">Acompanhando</span>
  if (ativo.modo_preco === 'manual') return formatarDinheiro(ativo.valor_atual_manual!, ativo.moeda)
  return (
    <>
      {formatarQuantidade(ativo.quantidade)}
      <span className="block text-nota text-secundario">quantidade</span>
    </>
  )
}

export function Carteira() {
  const categorias = useCategorias()
  const ativos = useAtivos()
  const tags = useTags()
  const [categoriaId, setCategoriaId] = useState<number | null>(null)
  const [tagId, setTagId] = useState<number | null>(null)
  // A folha guarda o conteúdo ao fechar, para ele não sumir no meio da animação.
  const [folha, setFolha] = useState<{ conteudo: Folha; aberta: boolean; vez: number } | null>(null)

  const abrir = (conteudo: Folha) => setFolha((f) => ({ conteudo, aberta: true, vez: (f?.vez ?? 0) + 1 }))
  const fechar = () => setFolha((f) => f && { ...f, aberta: false })

  if (!categorias.data || !ativos.data) {
    return (
      <Tela titulo="Carteira">
        <Card>
          <Estado
            erro={categorias.error ?? ativos.error}
            tentar={() => {
              categorias.refetch()
              ativos.refetch()
            }}
          />
        </Card>
      </Tela>
    )
  }

  const tagsEmUso = (tags.data ?? []).filter((t) => t.total_ativos > 0)
  // Uma tag que deixou de ser usada não pode continuar filtrando sem aparecer na tela.
  const tagAtiva = tagsEmUso.some((t) => t.id === tagId) ? tagId : null
  const visiveis = ativos.data.filter(
    (a) =>
      (categoriaId === null || a.categoria_id === categoriaId) &&
      (tagAtiva === null || a.tags.some((t) => t.id === tagAtiva)),
  )
  const grupos = categorias.data
    .map((categoria) => ({ categoria, itens: visiveis.filter((a) => a.categoria_id === categoria.id) }))
    .filter((g) => g.itens.length > 0)

  const conteudo = folha?.conteudo
  const selecionado = conteudo && conteudo.tipo !== 'novo' ? ativos.data.find((a) => a.id === conteudo.ativoId) : undefined

  return (
    <Tela titulo="Carteira">
      {ativos.data.length === 0 ? (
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
            <Card key={categoria.id} titulo={categoria.nome}>
              <ul className="-mx-2 divide-y divide-divisor">
                {itens.map((ativo) => (
                  <li key={ativo.id}>
                    <button
                      type="button"
                      onClick={() =>
                        abrir({ tipo: ativo.modo_preco === 'manual' ? 'valor' : 'editar', ativoId: ativo.id })
                      }
                      className="flex min-h-16 w-full items-center gap-3 rounded-xl px-2 py-2.5 text-left"
                    >
                      <span className="min-w-0 flex-1">
                        <span className="block font-medium break-words">{ativo.nome}</span>
                        <span className="text-nota text-secundario">
                          {[ativo.ticker ?? ativo.indexador, ativo.nota !== null && `nota ${Number(ativo.nota)}`]
                            .filter(Boolean)
                            .join(' · ')}
                        </span>
                        {ativo.tags.length > 0 && (
                          <span className="mt-1.5 flex flex-wrap gap-1.5">
                            {ativo.tags.map((t) => (
                              <EtiquetaTag key={t.id} tag={t} />
                            ))}
                          </span>
                        )}
                      </span>
                      <span className="shrink-0 text-right tabular-nums">
                        <Posicao ativo={ativo} />
                      </span>
                    </button>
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
