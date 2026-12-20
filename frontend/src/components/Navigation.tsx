import { NavLink } from 'react-router'
import { Icon, type IconName } from './Icon'

const ITEMS: { to: string; text: string; icon: IconName }[] = [
  { to: '/', text: 'Visão Geral', icon: 'overview' },
  { to: '/portfolio', text: 'Carteira', icon: 'portfolio' },
  { to: '/contribution', text: 'Aporte', icon: 'contribution' },
  { to: '/targets', text: 'Metas', icon: 'targets' },
]

/** A single navigation: tab bar on narrow screens, sidebar from 768px. */
export function Navigation() {
  return (
    <nav
      aria-label="Principal"
      className="material fixed inset-x-0 bottom-0 z-20 border-t border-separator pb-[env(safe-area-inset-bottom)] md:inset-y-0 md:right-auto md:w-60 md:border-t-0 md:border-r md:px-3 md:pt-8"
    >
      <p className="mb-5 hidden px-3 text-title md:block">Carteira</p>
      <ul className="flex md:flex-col md:gap-1">
        {ITEMS.map(({ to, text, icon }) => (
          <li key={to} className="flex-1">
            <NavLink
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex min-h-14 flex-col items-center justify-center gap-0.5 rounded-xl text-[0.6875rem] font-medium transition-colors md:min-h-11 md:flex-row md:justify-start md:gap-3 md:px-3 md:text-[0.9375rem] ${
                  isActive ? 'text-accent md:bg-fill' : 'text-secondary md:text-foreground'
                }`
              }
            >
              <Icon name={icon} />
              {text}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}
