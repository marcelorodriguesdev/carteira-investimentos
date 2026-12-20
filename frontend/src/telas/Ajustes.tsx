import { Card } from '../componentes/Card'
import { ConfiguracaoAporte } from '../componentes/ConfiguracaoAporte'
import { GestaoTags } from '../componentes/GestaoTags'
import { Segmented } from '../componentes/Segmented'
import { Tela } from '../componentes/Tela'
import { type Tema, useTema } from '../lib/tema'

const TEMAS: { valor: Tema; texto: string }[] = [
  { valor: 'auto', texto: 'Automático' },
  { valor: 'claro', texto: 'Claro' },
  { valor: 'escuro', texto: 'Escuro' },
]

export function Ajustes() {
  const [tema, setTema] = useTema()
  return (
    <Tela titulo="Ajustes">
      <Card titulo="Aparência">
        <Segmented rotulo="Tema" opcoes={TEMAS} valor={tema} aoMudar={setTema} />
      </Card>
      <Card titulo="Tags">
        <GestaoTags />
      </Card>
      <Card titulo="Backup">
        <p className="text-secundario">
          O app guarda uma cópia por dia na pasta dados/backups do Mac. Aqui você baixa uma cópia agora, em JSON.
        </p>
        <a
          href="/api/backup"
          download
          className="mt-2 inline-flex min-h-11 items-center font-medium text-destaque"
        >
          Baixar backup
        </a>
      </Card>
      <Card titulo="Cálculo das sugestões">
        <ConfiguracaoAporte />
      </Card>
    </Tela>
  )
}
