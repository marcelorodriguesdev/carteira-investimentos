/** Loading and failure messages for a query. */
export function QueryState({ error, retry }: { error: Error | null; retry: () => void }) {
  if (!error) return <p className="text-secondary">Carregando…</p>
  return (
    <div role="alert">
      <p>{error.message}</p>
      <button type="button" onClick={retry} className="min-h-11 font-medium text-accent">
        Tentar de novo
      </button>
    </div>
  )
}

export function ErrorMessage({ error }: { error: Error | null }) {
  return error ? (
    <p role="alert" className="text-caption font-medium text-danger">
      {error.message}
    </p>
  ) : null
}
