import type { Linha } from '../api/carteira'
import { formatarPercentual, formatarPreco, formatarQuantidade } from '../lib/formato'
import { mostrarValor, outra } from '../lib/moeda'
import { haQuanto } from '../lib/tempo'
import { EtiquetaTag } from './EtiquetaTag'

/** Um ativo na lista. A moeda nativa fica sempre em destaque, qualquer que seja o seletor. */
export function LinhaAtivo({ linha, agora, aoTocar }: { linha: Linha; agora: number; aoTocar: () => void }) {
  const { ativo, preco, valor } = linha
  const temPosicao = ativo.modo_preco === 'manual' ? Number(ativo.valor_atual_manual) > 0 : Number(ativo.quantidade) > 0
  const cotacao = preco && formatarPreco(preco.valor, ativo.moeda)

  const identificacao = [
    ativo.ticker ?? ativo.indexador,
    ativo.vencimento && `vence ${ativo.vencimento}`,
    ativo.modo_preco === 'mercado' &&
      (temPosicao ? `${formatarQuantidade(ativo.quantidade)} × ${cotacao ?? 'sem preço'}` : cotacao),
  ]
  const pesos = [
    temPosicao && linha.percentual_categoria && `${formatarPercentual(linha.percentual_categoria, 1)} da categoria`,
    temPosicao && linha.percentual_carteira && `${formatarPercentual(linha.percentual_carteira, 1)} da carteira`,
    ativo.nota !== null && `nota ${Number(ativo.nota)}`,
  ]
  const situacao =
    preco?.origem === 'manual'
      ? 'Preço manual'
      : preco?.atualizado_em
        ? `${preco.atrasado ? '⚠ Preço antigo, salvo' : 'Atualizado'} ${haQuanto(preco.atualizado_em, agora)}`
        : ativo.modo_preco === 'manual'
          ? `Atualizado ${haQuanto(ativo.atualizado_em, agora)}`
          : null

  const juntar = (partes: unknown[]) => partes.filter(Boolean).join(' · ')
  const principal = !temPosicao
    ? ativo.ativo_em_watchlist
      ? 'Acompanhando'
      : 'Sem posição'
    : valor
      ? mostrarValor(valor, ativo.moeda)
      : 'Sem preço'

  return (
    <button
      type="button"
      onClick={aoTocar}
      className="grid min-h-16 w-full grid-cols-[1fr_auto] gap-x-3 rounded-xl px-2 py-3 text-left text-nota text-secundario tabular-nums"
    >
      <span className="text-corpo font-medium break-words text-texto">{ativo.nome}</span>
      <span className={`text-right text-corpo ${temPosicao && valor ? 'font-medium text-texto' : ''}`}>{principal}</span>
      <span>{juntar(identificacao)}</span>
      <span className="text-right">{temPosicao && valor && mostrarValor(valor, outra(ativo.moeda))}</span>
      {[pesos, [situacao]].map(
        (partes, i) =>
          juntar(partes) && (
            <span key={i} className="col-span-2">
              {juntar(partes)}
            </span>
          ),
      )}
      {ativo.tags.length > 0 && (
        <span className="col-span-2 mt-1.5 flex flex-wrap gap-1.5 text-texto">
          {ativo.tags.map((t) => (
            <EtiquetaTag key={t.id} tag={t} />
          ))}
        </span>
      )}
    </button>
  )
}
