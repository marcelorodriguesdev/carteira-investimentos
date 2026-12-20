import { Card } from '../components/Card'
import { ContributionSettings } from '../components/ContributionSettings'
import { TagManager } from '../components/TagManager'
import { Segmented } from '../components/Segmented'
import { Screen } from '../components/Screen'
import { type Theme, useTheme } from '../lib/theme'

const THEMES: { value: Theme; text: string }[] = [
  { value: 'auto', text: 'Automático' },
  { value: 'light', text: 'Claro' },
  { value: 'dark', text: 'Escuro' },
]

export function Settings() {
  const [theme, setTheme] = useTheme()
  return (
    <Screen title="Ajustes">
      <Card title="Aparência">
        <Segmented label="Tema" options={THEMES} value={theme} onChange={setTheme} />
      </Card>
      <Card title="Tags">
        <TagManager />
      </Card>
      <Card title="Backup">
        <p className="text-secondary">
          O app guarda uma cópia por dia na pasta data/backups do Mac. Aqui você baixa uma cópia agora, em JSON.
        </p>
        <a
          href="/api/backup"
          download
          className="mt-2 inline-flex min-h-11 items-center font-medium text-accent"
        >
          Baixar backup
        </a>
      </Card>
      <Card title="Cálculo das sugestões">
        <ContributionSettings />
      </Card>
    </Screen>
  )
}
