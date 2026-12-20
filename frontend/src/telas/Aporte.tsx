import Decimal from 'decimal.js'
import { type FormEvent, useState } from 'react'
import { useSimular } from '../api/aportes'
import { useCategorias } from '../api/categorias'
import { Botao } from '../componentes/Botao'
import { Campo } from '../componentes/Campo'
import { Card } from '../componentes/Card'
import { MensagemErro } from '../componentes/Estado'
import { HistoricoAportes } from '../componentes/HistoricoAportes'
import { Sugestoes } from '../componentes/Sugestoes'
import { Tela } from '../componentes/Tela'
import { lerDecimal } from '../lib/formato'

export function Aporte() {
  const categorias = useCategorias()
  const simular = useSimular()
  const [texto, setTexto] = useState('')
  const [invalido, setInvalido] = useState(false)
  const [registrado, setRegistrado] = useState(false)

  function enviar(evento: FormEvent) {
    evento.preventDefault()
    const valor = lerDecimal(texto, 2)
    const valido = valor !== null && new Decimal(valor).gt(0)
    setInvalido(!valido)
    setRegistrado(false)
    if (valido) simular.mutate(valor)
  }

  return (
    <Tela titulo="Aporte">
      <Card>
        <form onSubmit={enviar} noValidate className="grid gap-4">
          <Campo
            rotulo="Quanto você vai aportar, em reais?"
            inputMode="decimal"
            placeholder="1.000,00"
            value={texto}
            erro={invalido ? 'Informe um valor maior que zero. Exemplo: 1.000,00' : null}
            onChange={(e) => {
              setInvalido(false)
              setTexto(e.target.value)
            }}
          />
          <MensagemErro erro={simular.error ?? categorias.error} />
          <Botao type="submit" disabled={simular.isPending}>
            {simular.isPending ? 'Analisando seus ativos…' : 'Simular'}
          </Botao>
        </form>
        <p className="mt-4 text-nota text-secundario">
          Sugestão baseada em regras e dados públicos, não é recomendação de investimento.
        </p>
      </Card>

      <div role="status" className={registrado ? '' : 'hidden'}>
        {registrado && (
          <p className="rounded-2xl bg-preenchimento px-4 py-3 font-medium">Aporte registrado. Sua carteira já está atualizada.</p>
        )}
      </div>

      {simular.data && categorias.data && (
        <Sugestoes
          key={simular.submittedAt}
          simulacao={simular.data}
          categorias={categorias.data}
          aoRegistrar={() => {
            simular.reset()
            setTexto('')
            setRegistrado(true)
            window.scrollTo({ top: 0 })
          }}
        />
      )}
      <HistoricoAportes aoDesfazer={() => setRegistrado(false)} />
    </Tela>
  )
}
