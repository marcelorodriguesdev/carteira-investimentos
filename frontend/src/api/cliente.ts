export async function buscar<T>(caminho: string): Promise<T> {
  const resposta = await fetch(`/api${caminho}`)
  if (!resposta.ok) throw new Error(`A API respondeu ${resposta.status}`)
  return resposta.json()
}
