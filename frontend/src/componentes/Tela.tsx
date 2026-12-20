import type { ReactNode } from 'react'
import { Link } from 'react-router'
import type { Moeda } from '../lib/formato'
import { useMoeda } from '../lib/moeda'
import { Icone } from './Icone'
import { Segmented } from './Segmented'

const MOEDAS: { valor: Moeda; texto: string }[] = [
  { valor: 'BRL', texto: 'R$' },
  { valor: 'USD', texto: 'US$' },
]

function SeletorMoeda() {
  const { moeda, mudar } = useMoeda()
  return <Segmented rotulo="Moeda dos totais" opcoes={MOEDAS} valor={moeda} aoMudar={mudar} />
}

interface Props {
  titulo: string
  /** Mostra o seletor R$/US$, nas telas com totais. */
  comMoeda?: boolean
  /** Usa mais da largura em telas grandes, para painéis em colunas. */
  larga?: boolean
  children: ReactNode
}

/** Moldura comum: título grande, moeda e atalho para os ajustes. */
export function Tela({ titulo, comMoeda, larga, children }: Props) {
  return (
    <main className={`mx-auto max-w-3xl px-4 ${larga ? 'xl:max-w-6xl' : ''} pt-[max(1.25rem,env(safe-area-inset-top))] pb-[calc(6rem+env(safe-area-inset-bottom))] md:px-8 md:pt-8 md:pb-12`}>
      <header className="mb-5 flex items-center gap-2.5">
        <h1 className={`min-w-0 flex-1 text-titulo-grande ${comMoeda ? 'max-md:text-[1.75rem]' : ''}`}>{titulo}</h1>
        {comMoeda && <SeletorMoeda />}
        <Link
          to="/ajustes"
          aria-label="Ajustes"
          className="grid size-11 shrink-0 place-items-center rounded-full bg-preenchimento text-destaque"
        >
          <Icone nome="ajustes" />
        </Link>
      </header>
      <div className="grid gap-4">{children}</div>
    </main>
  )
}
