import { useState } from 'react'
import { Botao } from '../componentes/Botao'
import { Card } from '../componentes/Card'
import { Segmented } from '../componentes/Segmented'
import { Sheet } from '../componentes/Sheet'
import { Tela } from '../componentes/Tela'
import { formatarDinheiro, type Moeda } from '../lib/formato'
import { type Tema, useTema } from '../lib/tema'

const TEMAS: { valor: Tema; texto: string }[] = [
  { valor: 'auto', texto: 'Automático' },
  { valor: 'claro', texto: 'Claro' },
  { valor: 'escuro', texto: 'Escuro' },
]

const MOEDAS: { valor: Moeda; texto: string }[] = [
  { valor: 'BRL', texto: 'R$' },
  { valor: 'USD', texto: 'US$' },
]

export function Ajustes() {
  const [tema, setTema] = useTema()
  const [moeda, setMoeda] = useState<Moeda>('BRL')
  const [folhaAberta, setFolhaAberta] = useState(false)

  return (
    <Tela titulo="Ajustes">
      <Card titulo="Aparência">
        <Segmented rotulo="Tema" opcoes={TEMAS} valor={tema} aoMudar={setTema} />
      </Card>

      <Card titulo="Demonstração dos componentes">
        <p className="mb-4 text-nota text-secundario">Valores fictícios. Este cartão sai do app na Fase 2.</p>
        <Segmented rotulo="Moeda do exemplo" opcoes={MOEDAS} valor={moeda} aoMudar={setMoeda} />
        <p className="my-5 text-titulo-grande tabular-nums">
          {formatarDinheiro(moeda === 'BRL' ? '6172.80' : '1234.56', moeda)}
        </p>
        <Botao className="w-full" onClick={() => setFolhaAberta(true)}>
          Abrir folha
        </Botao>
      </Card>

      <Sheet titulo="Exemplo de folha" aberta={folhaAberta} aoFechar={() => setFolhaAberta(false)}>
        <p className="mb-6 text-secundario">
          Este é o formato que o cadastro de ativos e a revisão do aporte vão usar.
        </p>
        <Botao className="w-full" onClick={() => setFolhaAberta(false)}>
          Concluir
        </Botao>
      </Sheet>
    </Tela>
  )
}
