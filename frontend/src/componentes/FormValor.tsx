import Decimal from 'decimal.js'
import { type FormEvent, useState } from 'react'
import { type Ativo, useAtualizarValor, useDesfazerValor, useValores, type ValorManual } from '../api/ativos'
import { formatarDinheiro, lerDecimal } from '../lib/formato'
import { Botao } from './Botao'
import { Campo } from './Campo'
import { Estado, MensagemErro } from './Estado'
import { Segmented } from './Segmented'

const MOTIVOS = [
  { valor: 'rendimento', texto: 'Rendimento' },
  { valor: 'movimentacao', texto: 'Aporte ou resgate' },
] as const

const NOME_ORIGEM: Record<ValorManual['origem'], string> = {
  cadastro: 'Cadastro',
  rendimento: 'Rendimento',
  aporte: 'Aporte',
  resgate: 'Resgate',
}

const formatoData = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'medium', timeStyle: 'short' })

interface Props {
  ativo: Ativo
  aoTerminar: () => void
  aoEditar: () => void
}

/** Atualização rápida do valor de um ativo manual. */
export function FormValor({ ativo, aoTerminar, aoEditar }: Props) {
  const [texto, setTexto] = useState('')
  const [motivo, setMotivo] = useState<(typeof MOTIVOS)[number]['valor']>('rendimento')
  const [invalido, setInvalido] = useState(false)
  const atualizar = useAtualizarValor(ativo.id)
  const desfazer = useDesfazerValor(ativo.id)
  const valores = useValores(ativo.id)

  const atual = ativo.valor_atual_manual!
  const novo = lerDecimal(texto, 2)
  const diferenca = novo === null ? null : new Decimal(novo).minus(atual)

  function enviar(evento: FormEvent) {
    evento.preventDefault()
    setInvalido(novo === null)
    if (novo === null) return
    atualizar.mutate({ valor: novo, movimentacao: motivo === 'movimentacao' }, { onSuccess: aoTerminar })
  }

  return (
    <div className="grid gap-6">
      <form onSubmit={enviar} noValidate className="grid gap-4">
        <div>
          <p className="text-nota text-secundario">Valor atual</p>
          <p className="text-titulo-grande tabular-nums">{formatarDinheiro(atual, ativo.moeda)}</p>
        </div>
        <Campo
          rotulo="Novo valor total"
          inputMode="decimal"
          data-foco
          value={texto}
          erro={invalido ? 'Valor inválido. Exemplo: 1234,56' : null}
          ajuda={
            diferenca
              ? `Diferença: ${diferenca.gt(0) ? '+' : ''}${formatarDinheiro(diferenca, ativo.moeda)}`
              : 'Digite o total que aparece no banco, não só a diferença.'
          }
          onChange={(e) => {
            setInvalido(false)
            setTexto(e.target.value)
          }}
        />
        <Segmented rotulo="Motivo da diferença" opcoes={MOTIVOS} valor={motivo} aoMudar={setMotivo} />
        <MensagemErro erro={atualizar.error} />
        <Botao type="submit" disabled={atualizar.isPending || desfazer.isPending}>
          Atualizar valor
        </Botao>
      </form>

      <section>
        <h3 className="mb-1 font-semibold">Histórico</h3>
        {valores.data ? (
          <ul className="divide-y divide-divisor">
            {valores.data.map((v) => (
              <li key={v.id} className="flex min-h-14 items-center justify-between gap-3">
                <span>
                  {NOME_ORIGEM[v.origem]}
                  <span className="block text-nota text-secundario">{formatoData.format(new Date(v.data))}</span>
                </span>
                <span className="tabular-nums">{formatarDinheiro(v.valor, ativo.moeda)}</span>
              </li>
            ))}
          </ul>
        ) : (
          <Estado erro={valores.error} tentar={valores.refetch} />
        )}
        <MensagemErro erro={desfazer.error} />
        {valores.data && valores.data.length > 1 && (
          <button
            type="button"
            disabled={desfazer.isPending || valores.isFetching}
            onClick={() => desfazer.mutate(valores.data[0]!.id)}
            className="min-h-11 font-medium text-destaque disabled:opacity-40"
          >
            Desfazer última atualização
          </button>
        )}
      </section>

      <Botao variante="secundario" onClick={aoEditar}>
        Editar dados do ativo
      </Botao>
    </div>
  )
}
