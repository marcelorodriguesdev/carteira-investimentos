import Decimal from 'decimal.js'
import { useState } from 'react'
import { type ItemSimulado, useConfirmarAporte, useRevisao } from '../api/aportes'
import { criarChaveiro } from '../lib/aporte'
import { formatarDinheiro, formatarPreco, formatarQuantidade, lerDecimal, paraCampo } from '../lib/formato'
import { Botao } from './Botao'
import { Campo } from './Campo'
import { Estado, MensagemErro } from './Estado'
import { Sheet } from './Sheet'

interface Props {
  aberta: boolean
  escolhidos: { item: ItemSimulado; valor: string }[]
  aporte: string
  cambio: string
  aoVoltar: () => void
  aoRegistrar: () => void
}

export function RevisaoAporte({ aberta, escolhidos, aporte, cambio, aoVoltar, aoRegistrar }: Props) {
  const [textoCambio, setTextoCambio] = useState(() => paraCampo(cambio))
  const [chaveiro] = useState(() => criarChaveiro())
  const lido = lerDecimal(textoCambio, 8)
  const cambioLido = lido !== null && new Decimal(lido).gt(0) && new Decimal(lido).lte(1000) ? lido : null
  const revisao = useRevisao(
    escolhidos.map(({ item, valor }) => ({ ativo_id: item.ativo_id, valor_brl: valor })),
    cambioLido,
    aberta,
  )
  const confirmar = useConfirmarAporte()
  const dados = revisao.data
  const emDia = dados !== undefined && !revisao.isFetching && !revisao.error && cambioLido !== null
  const sobra = dados && new Decimal(aporte).minus(dados.total_brl)

  function registrar() {
    if (!emDia) return
    const conteudo = {
      cambio: dados.cambio,
      itens: dados.itens.map((i) => {
        const { item } = escolhidos.find((e) => e.item.ativo_id === i.ativo_id)!
        const sugerido = new Decimal(item.valor_brl).gt(0)
        return {
          ativo_id: i.ativo_id,
          valor_brl: i.valor_informado,
          preco: i.preco,
          score: item.score,
          motivo: sugerido ? item.motivo : 'Incluído por você',
        }
      }),
    }
    confirmar.mutate(
      { chave: chaveiro.chaveDe(conteudo), ...conteudo },
      {
        onSuccess: () => {
          chaveiro.esquecer()
          aoRegistrar()
        },
      },
    )
  }

  return (
    <Sheet titulo="Você está prestes a registrar este aporte" aberta={aberta} aoFechar={aoVoltar}>
      <div className="grid gap-4">
        {escolhidos.some(({ item }) => item.moeda === 'USD') && (
          <Campo
            rotulo="Câmbio pago, em reais por dólar"
            inputMode="decimal"
            value={textoCambio}
            erro={cambioLido === null ? 'Valor inválido. Exemplo: 5,65' : null}
            ajuda="Se a corretora cobrou spread ou IOF, informe o câmbio final."
            onChange={(e) => setTextoCambio(e.target.value)}
          />
        )}
        {dados ? (
          <div className={revisao.isFetching ? 'opacity-60' : ''}>
            <ul className="divide-y divide-divisor">
              {dados.itens.map((i) => (
                <li key={i.ativo_id} className="flex justify-between gap-4 py-3">
                  <span className="min-w-0">
                    <span className="block break-words">{i.nome}</span>
                    <span className="block text-nota text-secundario tabular-nums">
                      {i.quantidade !== null && i.preco !== null
                        ? `${formatarQuantidade(i.quantidade)} × ${formatarPreco(i.preco, i.moeda)}`
                        : 'Soma ao valor atual'}
                    </span>
                  </span>
                  <span className="shrink-0 text-right font-medium tabular-nums">
                    {formatarDinheiro(i.valor_brl, 'BRL')}
                    {i.moeda === 'USD' && (
                      <span className="block text-nota font-normal text-secundario">
                        {formatarDinheiro(i.valor_nativo, 'USD')}
                      </span>
                    )}
                  </span>
                </li>
              ))}
            </ul>
            <p className="flex justify-between gap-4 border-t border-divisor pt-3 font-semibold tabular-nums">
              <span>Total registrado</span>
              <span>{formatarDinheiro(dados.total_brl, 'BRL')}</span>
            </p>
            {sobra && !sobra.isZero() && (
              <p className="mt-1 text-nota text-secundario">
                {sobra.gt(0)
                  ? `${formatarDinheiro(sobra, 'BRL')} do aporte ficam de fora.`
                  : `São ${formatarDinheiro(sobra.abs(), 'BRL')} a mais do que você informou.`}
              </p>
            )}
            {dados.avisos.map((a) => (
              <p key={a} className="mt-2 rounded-xl bg-preenchimento px-3 py-2 text-nota">
                {a}
              </p>
            ))}
          </div>
        ) : (
          cambioLido !== null && <Estado erro={revisao.error} tentar={revisao.refetch} />
        )}
        {dados && <MensagemErro erro={revisao.error} />}
        <p className="text-nota text-secundario">
          Isto só atualiza a carteira no app. A compra é feita por você, na corretora.
        </p>
        <MensagemErro erro={confirmar.error} />
        <div className="grid grid-cols-2 gap-3">
          <Botao variante="secundario" onClick={aoVoltar}>
            Voltar
          </Botao>
          <Botao disabled={!emDia || !dados.itens.length || confirmar.isPending} onClick={registrar}>
            {confirmar.isPending ? 'Registrando…' : 'Confirmar'}
          </Botao>
        </div>
      </div>
    </Sheet>
  )
}
