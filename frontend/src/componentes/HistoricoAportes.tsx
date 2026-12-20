import { type Aporte, useAportes, useDesfazerAporte } from '../api/aportes'
import { formatarDinheiro, formatarPreco, formatarQuantidade } from '../lib/formato'
import { BotaoRemover } from './BotaoRemover'
import { Card } from './Card'
import { Estado } from './Estado'

const formatoData = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'medium' })
const formatoHora = new Intl.DateTimeFormat('pt-BR', { timeStyle: 'short' })

export function HistoricoAportes({ aoDesfazer }: { aoDesfazer: () => void }) {
  const aportes = useAportes()
  const desfazer = useDesfazerAporte()
  const ultimo = aportes.data?.find((a) => a.pode_desfazer)
  return (
    <Card titulo="Histórico de aportes">
      {!aportes.data ? (
        <Estado erro={aportes.error} tentar={aportes.refetch} />
      ) : aportes.data.length === 0 ? (
        <p className="text-secundario">Os aportes que você confirmar aparecem aqui.</p>
      ) : (
        <>
          <ul className="divide-y divide-divisor">
            {aportes.data.map((a) => (
              <li key={a.id}>
                <Linha aporte={a} />
              </li>
            ))}
          </ul>
          {ultimo && (
            <BotaoRemover
              key={ultimo.id}
              rotulo="Desfazer último aporte"
              acao="Desfazer"
              aviso={`O aporte de ${formatarDinheiro(ultimo.valor_total_brl, 'BRL')}, de ${formatoData.format(new Date(ultimo.data))}, sai da carteira. Ele continua no histórico como desfeito.`}
              pendente={desfazer.isPending}
              erro={desfazer.error}
              aoConfirmar={() => desfazer.mutate(ultimo.id, { onSuccess: aoDesfazer })}
            />
          )}
        </>
      )}
    </Card>
  )
}

function Linha({ aporte }: { aporte: Aporte }) {
  const desfeito = aporte.status === 'desfeito'
  return (
    <details>
      <summary className="flex min-h-14 cursor-pointer items-center justify-between gap-3">
        <span>
          {formatoData.format(new Date(aporte.data))}
          <span className="block text-nota text-secundario">
            {formatoHora.format(new Date(aporte.data))} ·{' '}
            {desfeito ? 'Desfeito' : aporte.itens.length === 1 ? '1 ativo' : `${aporte.itens.length} ativos`}
          </span>
        </span>
        <span className={`font-medium tabular-nums ${desfeito ? 'text-secundario line-through' : ''}`}>
          {formatarDinheiro(aporte.valor_total_brl, 'BRL')}
        </span>
      </summary>
      <ul className="grid gap-3 pb-4 text-nota">
        {aporte.itens.map((i) => (
          <li key={i.ativo_id}>
            <span className="flex justify-between gap-4 font-medium tabular-nums">
              <span>{i.nome}</span>
              {formatarDinheiro(i.valor_brl, 'BRL')}
            </span>
            {i.quantidade !== null && i.preco !== null && (
              <span className="block text-secundario tabular-nums">
                {formatarQuantidade(i.quantidade)} × {formatarPreco(i.preco, i.moeda)}
              </span>
            )}
            <span className="block text-secundario">{i.motivo}</span>
          </li>
        ))}
        <li className="text-secundario tabular-nums">Dólar a {formatarDinheiro(aporte.cambio_usado, 'BRL')}</li>
      </ul>
    </details>
  )
}
