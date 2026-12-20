type Method = 'GET' | 'POST' | 'PUT' | 'DELETE'

/** The error's `message` is ready to show to the user. */
export async function api<T>(path: string, method: Method = 'GET', body?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method: method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new Error('Não consegui falar com o servidor. Ele está rodando?')
  }
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new Error(
      typeof error?.detail === 'string' ? error.detail : `Algo deu errado no servidor (${response.status})`,
    )
  }
  return response.status === 204 ? (undefined as T) : response.json()
}
