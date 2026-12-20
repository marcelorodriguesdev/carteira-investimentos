import type { ReactNode } from 'react'
import type { DadosCarteira } from '../api/carteira'
import { useCotacoes } from '../api/carteira'
import { formatarDinheiro } from '../lib/formato'
import { mostrarValor, outra, useMoeda } from '../lib/moeda'
import { haQuanto, useAgora } from '../lib/tempo'
import { Card } from './Card'

const lista = new Intl.ListFormat('pt-BR')

interface Props {
  titulo?: string
  carteira: Pick<DadosCarteira, 'total' | 'cambio' | 'cotacoes_em' | 'sem_preco'>
  children?: ReactNode
}

/** Total, câmbio e situação das cotações. */
export function ResumoCarteira({ titulo = 'Total', carteira, children }: Props) {
  const { moeda } = useMoeda()
  const agora = useAgora()
  const { falhas, erro, atualizando, atualizar } = useCotacoes()

  const sumidos = falhas.filter((f) => f.motivo === 'nao_encontrado').map((f) => f.ticker)
  const semResposta = falhas.some((f) => f.motivo === 'indisponivel')
  const avisos = [
    erro?.message,
    semResposta &&
      (carteira.cotacoes_em
        ? 'O Yahoo não respondeu a tudo. Estou usando os últimos preços salvos.'
        : 'O Yahoo não respondeu. Tente atualizar em instantes.'),
    sumidos.length > 0 && `O Yahoo não tem preço para ${lista.format(sumidos)}. Confira o ticker ou informe um preço manual.`,
    carteira.sem_preco > 0 &&
      !atualizando &&
      (carteira.sem_preco === 1
        ? '1 ativo está sem preço e ficou fora do total.'
        : `${carteira.sem_preco} ativos estão sem preço e ficaram fora do total.`),
  ].filter(Boolean)

  return (
    <Card>
      <p className="text-nota text-secundario">{titulo}</p>
      <p className="text-titulo-grande tabular-nums">{mostrarValor(carteira.total, moeda)}</p>
      <p className="text-secundario tabular-nums">{mostrarValor(carteira.total, outra(moeda))}</p>

      {children}

      <div className="mt-3 flex items-center justify-between gap-3 border-t border-divisor pt-2">
        <p className="text-nota text-secundario">
          {carteira.cambio && (
            <span className="block tabular-nums">Dólar a {formatarDinheiro(carteira.cambio.valor, 'BRL')}</span>
          )}
          {carteira.cotacoes_em
            ? `Atualizado ${haQuanto(carteira.cotacoes_em, agora)}`
            : atualizando
              ? 'Buscando cotações…'
              : 'Sem cotações ainda'}
        </p>
        <button
          type="button"
          disabled={atualizando}
          onClick={atualizar}
          className="flex min-h-11 shrink-0 items-center gap-2 font-medium text-destaque disabled:text-secundario"
        >
          {atualizando && (
            <span
              aria-hidden
              className="size-4 animate-spin rounded-full border-2 border-current border-r-transparent"
            />
          )}
          {atualizando ? 'Atualizando…' : 'Atualizar agora'}
        </button>
      </div>

      <div role="status">
        {avisos.map((aviso) => (
          <p key={String(aviso)} className="mt-2 rounded-xl bg-preenchimento px-3 py-2 text-nota">
            {aviso}
          </p>
        ))}
      </div>
    </Card>
  )
}
