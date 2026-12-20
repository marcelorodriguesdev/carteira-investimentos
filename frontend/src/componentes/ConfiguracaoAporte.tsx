import { type FormEvent, useState } from 'react'
import { type Configuracao, useConfiguracao, useSalvarConfiguracao } from '../api/aportes'
import { lerDecimal, paraCampo } from '../lib/formato'
import { Botao } from './Botao'
import { Campo } from './Campo'
import { Estado, MensagemErro } from './Estado'

const GRUPOS: { titulo: string; nota: string; campos: [chave: string, rotulo: string, casas: number][] }[] = [
  {
    titulo: 'Pesos para ações',
    nota: 'Quanto cada critério conta no score. Vale a proporção entre eles.',
    campos: [
      ['peso_buffett', 'Qualidade e preço (Buffett)', 0],
      ['peso_lynch', 'Crescimento (Lynch)', 0],
      ['peso_em_baixa', 'Em baixa', 0],
      ['peso_deficit', 'Espaço até o alvo', 0],
      ['peso_nota', 'Minha nota', 0],
    ],
  },
  {
    titulo: 'Pesos para ETFs, FIIs, cripto e renda fixa',
    nota: 'A renda fixa não usa “Em baixa”.',
    campos: [
      ['sem_fundamentos_em_baixa', 'Em baixa', 0],
      ['sem_fundamentos_deficit', 'Espaço até o alvo', 0],
      ['sem_fundamentos_nota', 'Minha nota', 0],
    ],
  },
  {
    titulo: 'Limites',
    nota: 'Abaixo da qualidade mínima, a queda de uma ação não conta como oportunidade.',
    campos: [
      ['piso_qualidade', 'Qualidade mínima (0 a 100)', 0],
      ['concentracao_maxima', 'Máximo por ativo em cada categoria (%)', 0],
      ['minimo_por_ativo', 'Valor mínimo por ativo (R$)', 2],
    ],
  },
  {
    titulo: 'Faixas de preço das ações',
    nota: 'No limite barato ou abaixo, pontuação máxima. No caro ou acima, zero.',
    campos: [
      ['pl_barato', 'P/L barato', 2],
      ['pl_caro', 'P/L caro', 2],
      ['pvp_barato', 'P/VP barato', 2],
      ['pvp_caro', 'P/VP caro', 2],
    ],
  },
]

export function ConfiguracaoAporte() {
  const { data, error, refetch } = useConfiguracao()
  return data ? <Formulario atual={data.atual} padrao={data.padrao} /> : <Estado erro={error} tentar={refetch} />
}

const paraTextos = (dados: Configuracao) =>
  Object.fromEntries(Object.entries(dados).map(([k, v]) => [k, typeof v === 'string' ? paraCampo(v) : v]))

function Formulario({ atual, padrao }: { atual: Configuracao; padrao: Configuracao }) {
  const [campos, setCampos] = useState(() => paraTextos(atual))
  const [tentou, setTentou] = useState(false)
  const salvar = useSalvarConfiguracao()

  const ler = (chave: string, casas: number) => lerDecimal(String(campos[chave]), casas)
  const invalido = GRUPOS.some((g) => g.campos.some(([chave, , casas]) => ler(chave, casas) === null))

  function mudar(novos: Configuracao) {
    salvar.reset()
    setCampos(novos)
  }

  function enviar(evento: FormEvent) {
    evento.preventDefault()
    setTentou(true)
    if (invalido) return
    const numeros = GRUPOS.flatMap((g) => g.campos.map(([chave, , casas]) => [chave, ler(chave, casas)!]))
    salvar.mutate({ ...Object.fromEntries(numeros), cotas_inteiras_b3: campos.cotas_inteiras_b3! })
  }

  return (
    <form onSubmit={enviar} noValidate className="grid gap-6">
      {GRUPOS.map((g) => (
        <fieldset key={g.titulo}>
          <legend className="font-semibold">{g.titulo}</legend>
          <p className="mb-3 text-nota text-secundario">{g.nota}</p>
          <div className="grid items-end gap-3 sm:grid-cols-2">
            {g.campos.map(([chave, rotulo, casas]) => (
              <Campo
                key={chave}
                rotulo={rotulo}
                inputMode={casas ? 'decimal' : 'numeric'}
                value={String(campos[chave])}
                erro={tentou && ler(chave, casas) === null ? 'Número inválido' : null}
                onChange={(e) => mudar({ ...campos, [chave]: e.target.value })}
              />
            ))}
          </div>
        </fieldset>
      ))}
      <label className="flex min-h-11 cursor-pointer items-center gap-3">
        <input
          type="checkbox"
          className="size-6 shrink-0 accent-botao"
          checked={campos.cotas_inteiras_b3 === true}
          onChange={(e) => mudar({ ...campos, cotas_inteiras_b3: e.target.checked })}
        />
        Comprar ativos da B3 só em cotas inteiras
      </label>
      <MensagemErro erro={salvar.error} />
      <p role="status" className={salvar.isSuccess ? 'text-nota font-medium' : 'sr-only'}>
        {salvar.isSuccess && 'Salvo. Vale a partir da próxima simulação.'}
      </p>
      <div className="grid grid-cols-2 gap-3">
        <Botao variante="secundario" onClick={() => mudar(paraTextos(padrao))}>
          Voltar ao padrão
        </Botao>
        <Botao type="submit" disabled={salvar.isPending}>
          Salvar
        </Botao>
      </div>
    </form>
  )
}
