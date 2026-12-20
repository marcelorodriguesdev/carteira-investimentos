const CAMINHOS = {
  visao: 'M12 3a9 9 0 1 0 9 9h-9V3Z M16 3.9A9 9 0 0 1 20.1 8H16V3.9Z',
  carteira: 'M4 7.5h14.5A1.5 1.5 0 0 1 20 9v9a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 18V6.5A1.5 1.5 0 0 1 5.5 5H17 M16 13.5h.01',
  aporte: 'M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17Z M12 8v8 M8 12h8',
  metas: 'M4 7h9 M17 7h3 M15 5a2 2 0 1 0 0 4 2 2 0 0 0 0-4Z M4 17h3 M11 17h9 M9 15a2 2 0 1 0 0 4 2 2 0 0 0 0-4Z',
  ajustes: 'M5 12h.01 M12 12h.01 M19 12h.01',
}

export type NomeIcone = keyof typeof CAMINHOS

export function Icone({ nome, tamanho = 26 }: { nome: NomeIcone; tamanho?: number }) {
  return (
    <svg
      aria-hidden
      width={tamanho}
      height={tamanho}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={nome === 'ajustes' ? 3 : 1.7}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={CAMINHOS[nome]} />
    </svg>
  )
}
