/** Mensagens de carregamento e falha de uma consulta. */
export function Estado({ erro, tentar }: { erro: Error | null; tentar: () => void }) {
  if (!erro) return <p className="text-secundario">Carregando…</p>
  return (
    <div role="alert">
      <p>{erro.message}</p>
      <button type="button" onClick={tentar} className="min-h-11 font-medium text-destaque">
        Tentar de novo
      </button>
    </div>
  )
}

export function MensagemErro({ erro }: { erro: Error | null }) {
  return erro ? (
    <p role="alert" className="text-nota font-medium text-erro">
      {erro.message}
    </p>
  ) : null
}
