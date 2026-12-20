import { NavLink } from 'react-router'
import { Icone, type NomeIcone } from './Icone'

const ITENS: { para: string; texto: string; icone: NomeIcone }[] = [
  { para: '/', texto: 'Visão Geral', icone: 'visao' },
  { para: '/carteira', texto: 'Carteira', icone: 'carteira' },
  { para: '/aporte', texto: 'Aporte', icone: 'aporte' },
  { para: '/metas', texto: 'Metas', icone: 'metas' },
]

/** Uma só navegação: tab bar no celular, sidebar a partir de 768px. */
export function Navegacao() {
  return (
    <nav
      aria-label="Principal"
      className="material fixed inset-x-0 bottom-0 z-20 border-t border-divisor pb-[env(safe-area-inset-bottom)] md:inset-y-0 md:right-auto md:w-60 md:border-t-0 md:border-r md:px-3 md:pt-8"
    >
      <p className="mb-5 hidden px-3 text-titulo md:block">Carteira</p>
      <ul className="flex md:flex-col md:gap-1">
        {ITENS.map(({ para, texto, icone }) => (
          <li key={para} className="flex-1">
            <NavLink
              to={para}
              end={para === '/'}
              className={({ isActive }) =>
                `flex min-h-14 flex-col items-center justify-center gap-0.5 rounded-xl text-[0.6875rem] font-medium transition-colors md:min-h-11 md:flex-row md:justify-start md:gap-3 md:px-3 md:text-[0.9375rem] ${
                  isActive ? 'text-destaque md:bg-preenchimento' : 'text-secundario md:text-texto'
                }`
              }
            >
              <Icone nome={icone} />
              {texto}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}
