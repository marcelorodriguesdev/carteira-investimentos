type Metodo = 'GET' | 'POST' | 'PUT' | 'DELETE'

/** O `message` do erro já vem pronto para mostrar ao usuário. */
export async function api<T>(caminho: string, metodo: Metodo = 'GET', corpo?: unknown): Promise<T> {
  let resposta: Response
  try {
    resposta = await fetch(`/api${caminho}`, {
      method: metodo,
      headers: corpo === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: corpo === undefined ? undefined : JSON.stringify(corpo),
    })
  } catch {
    throw new Error('Não consegui falar com o servidor. Ele está rodando?')
  }
  if (!resposta.ok) {
    const erro = await resposta.json().catch(() => null)
    throw new Error(
      typeof erro?.detail === 'string' ? erro.detail : `Algo deu errado no servidor (${resposta.status})`,
    )
  }
  return resposta.status === 204 ? (undefined as T) : resposta.json()
}
