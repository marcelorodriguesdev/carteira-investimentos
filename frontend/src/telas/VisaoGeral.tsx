import { Card } from '../componentes/Card'
import { EmBreve } from '../componentes/EmBreve'
import { ListaCategorias } from '../componentes/ListaCategorias'
import { Tela } from '../componentes/Tela'

export function VisaoGeral() {
  return (
    <Tela titulo="Visão Geral">
      <EmBreve
        icone="visao"
        titulo="Seu patrimônio aparecerá aqui"
        texto="Total, rendimento e evolução chegam na Fase 4."
      />
      <Card titulo="Metas por categoria">
        <ListaCategorias />
      </Card>
    </Tela>
  )
}
