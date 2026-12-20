import { useState } from 'react'
import { Botao } from './Botao'
import { MensagemErro } from './Estado'

interface Props {
  rotulo: string
  aviso: string
  /** Texto do botão que confirma. */
  acao?: string
  pendente: boolean
  erro: Error | null
  aoConfirmar: () => void
}

/** Pede confirmação no próprio lugar, sem abrir outra janela. */
export function BotaoRemover({ rotulo, aviso, acao = 'Remover', pendente, erro, aoConfirmar }: Props) {
  const [confirmando, setConfirmando] = useState(false)
  if (!confirmando) {
    return (
      <button type="button" onClick={() => setConfirmando(true)} className="min-h-11 w-full font-medium text-erro">
        {rotulo}
      </button>
    )
  }
  return (
    <div role="group" aria-label={rotulo} className="grid gap-3 rounded-2xl bg-fundo p-4">
      <p className="text-nota">{aviso}</p>
      <MensagemErro erro={erro} />
      <div className="grid grid-cols-2 gap-3">
        <Botao variante="secundario" autoFocus onClick={() => setConfirmando(false)}>
          Cancelar
        </Botao>
        <Botao variante="secundario" className="text-erro!" disabled={pendente} onClick={aoConfirmar}>
          {acao}
        </Botao>
      </div>
    </div>
  )
}
