import { type FormEvent, useState } from 'react'
import {
  type Ativo,
  type ModoPreco,
  type Subtipo,
  useCriarAtivo,
  useEditarAtivo,
  useRemoverAtivo,
} from '../api/ativos'
import { useConsultaTicker } from '../api/carteira'
import type { Categoria, SlugCategoria } from '../api/categorias'
import { formatarPreco, lerDecimal, paraCampo } from '../lib/formato'
import { Botao } from './Botao'
import { BotaoRemover } from './BotaoRemover'
import { Campo, Selecao } from './Campo'
import { MensagemErro } from './Estado'
import { Segmented } from './Segmented'
import { SeletorTags } from './SeletorTags'

const SUBTIPOS: Record<SlugCategoria, Subtipo[]> = {
  stocks: ['acao', 'etf'],
  'renda-fixa-br': ['renda_fixa'],
  cripto: ['cripto'],
  'acoes-brasileiras': ['acao', 'fii', 'etf'],
}
const NOME_SUBTIPO: Record<Subtipo, string> = {
  acao: 'Ação',
  etf: 'ETF',
  fii: 'FII',
  cripto: 'Cripto',
  renda_fixa: 'Renda fixa',
}
const EXEMPLO_TICKER: Record<SlugCategoria, string> = {
  stocks: 'Ex.: VOO, AAPL',
  'renda-fixa-br': '',
  cripto: 'Ex.: BTC, ETH',
  'acoes-brasileiras': 'Ex.: PETR4, HGLG11',
}
const MODOS: { valor: ModoPreco; texto: string }[] = [
  { valor: 'mercado', texto: 'Cotação' },
  { valor: 'manual', texto: 'Valor manual' },
]
const ERRO_VALOR = 'Valor inválido. Exemplo: 1234,56'
const ERRO_QUANTIDADE = 'Número inválido. Use vírgula nas casas decimais, como 1,234'

interface Props {
  categorias: Categoria[]
  categoriaInicial?: number
  ativo?: Ativo
  aoTerminar: () => void
}

export function FormAtivo({ categorias, categoriaInicial, ativo, aoTerminar }: Props) {
  const [campos, setCampos] = useState({
    categoriaId: ativo?.categoria_id ?? categoriaInicial ?? categorias[0]!.id,
    nome: ativo?.nome ?? '',
    ticker: ativo?.ticker ?? '',
    subtipo: ativo?.subtipo ?? ('acao' as Subtipo),
    modo: ativo?.modo_preco ?? ('mercado' as ModoPreco),
    quantidade: ativo ? paraCampo(ativo.quantidade) : '',
    precoManual: paraCampo(ativo?.preco_manual ?? null),
    valorAtual: '',
    nota: ativo?.nota ? String(Number(ativo.nota)) : '',
    acompanhar: ativo?.ativo_em_watchlist ?? false,
    valorAplicado: paraCampo(ativo?.valor_aplicado ?? null),
    vencimento: ativo?.vencimento ?? '',
    indexador: ativo?.indexador ?? '',
    tags: ativo?.tags ?? [],
  })
  const [erros, setErros] = useState<Record<string, string>>({})
  const consulta = useConsultaTicker()
  const criar = useCriarAtivo()
  const editar = useEditarAtivo(ativo?.id ?? 0)
  const remover = useRemoverAtivo(ativo?.id ?? 0)
  const pendente = criar.isPending || editar.isPending || remover.isPending

  const categoria = categorias.find((c) => c.id === campos.categoriaId)!
  const rendaFixa = categoria.slug === 'renda-fixa-br'
  const modo: ModoPreco = rendaFixa ? 'manual' : campos.modo
  const subtipos = SUBTIPOS[categoria.slug]
  const subtipo = subtipos.includes(campos.subtipo) ? campos.subtipo : subtipos[0]!
  // Trocar a moeda mudaria o sentido dos valores já gravados.
  const categoriasPossiveis = ativo
    ? categorias.filter((c) => c.moeda_base === ativo.moeda && (modo === 'manual' || c.slug !== 'renda-fixa-br'))
    : categorias

  function mudar(novos: Partial<typeof campos>) {
    setCampos((atuais) => ({ ...atuais, ...novos }))
  }

  function conferirTicker() {
    const ticker = campos.ticker.trim()
    if (!ticker || ticker === ativo?.ticker) return
    consulta.mutate(
      { ticker, categoriaId: campos.categoriaId },
      {
        onSuccess: (dados) =>
          setCampos((atuais) => ({
            ...atuais,
            nome: atuais.nome || (dados.nome ?? ''),
            subtipo: dados.tipo === 'ETF' ? 'etf' : atuais.subtipo,
          })),
      },
    )
  }

  function enviar(evento: FormEvent) {
    evento.preventDefault()
    const novosErros: Record<string, string> = {}
    const ler = (campo: 'quantidade' | 'precoManual' | 'valorAtual' | 'valorAplicado', casas: number, erro: string) => {
      const valor = lerDecimal(campos[campo], casas)
      if (valor === null) novosErros[campo] = erro
      return valor
    }

    if (!campos.nome.trim()) novosErros.nome = 'Dê um nome ao ativo'
    if (modo === 'mercado' && !campos.ticker.trim()) novosErros.ticker = 'Informe o ticker'
    const comPosicao = !campos.acompanhar
    const quantidade = modo === 'mercado' && comPosicao ? ler('quantidade', 12, ERRO_QUANTIDADE) : '0'
    const precoManual = modo === 'mercado' && campos.precoManual.trim() ? ler('precoManual', 10, ERRO_QUANTIDADE) : null
    const valorAtual = modo === 'manual' && !ativo ? (comPosicao ? ler('valorAtual', 2, ERRO_VALOR) : '0') : null
    const valorAplicado = campos.valorAplicado.trim() ? ler('valorAplicado', 2, ERRO_VALOR) : null
    setErros(novosErros)
    if (Object.keys(novosErros).length) return

    const dados = {
      categoria_id: categoria.id,
      nome: campos.nome.trim(),
      ticker: modo === 'mercado' ? campos.ticker.trim() : null,
      subtipo,
      quantidade: quantidade!,
      preco_manual: precoManual,
      nota: campos.nota || null,
      ativo_em_watchlist: campos.acompanhar,
      valor_aplicado: valorAplicado,
      vencimento: (rendaFixa && campos.vencimento.trim()) || null,
      indexador: (rendaFixa && campos.indexador.trim()) || null,
      tag_ids: campos.tags.map((t) => t.id),
    }
    if (ativo) editar.mutate(dados, { onSuccess: aoTerminar })
    else criar.mutate({ ...dados, modo_preco: modo, valor_atual_manual: valorAtual }, { onSuccess: aoTerminar })
  }

  const simbolo = categoria.moeda_base === 'USD' ? 'US$' : 'R$'
  // Com valor lançado, só a tela de valor pode zerar a posição de um ativo manual.
  const podeAcompanhar = !(ativo?.modo_preco === 'manual' && Number(ativo.valor_atual_manual) > 0)

  return (
    <form onSubmit={enviar} noValidate className="grid gap-5">
      <Selecao
        rotulo="Categoria"
        value={campos.categoriaId}
        onChange={(e) => {
          consulta.reset()
          mudar({ categoriaId: Number(e.target.value) })
        }}
      >
        {categoriasPossiveis.map((c) => (
          <option key={c.id} value={c.id}>
            {c.nome}
          </option>
        ))}
      </Selecao>

      {!rendaFixa && !ativo && (
        <Segmented rotulo="Como acompanhar o preço" opcoes={MODOS} valor={modo} aoMudar={(m) => mudar({ modo: m })} />
      )}

      {subtipos.length > 1 && (
        <Segmented
          rotulo="Tipo"
          opcoes={subtipos.map((s) => ({ valor: s, texto: NOME_SUBTIPO[s] }))}
          valor={subtipo}
          aoMudar={(s) => mudar({ subtipo: s })}
        />
      )}

      {modo === 'mercado' && (
        <Campo
          rotulo="Ticker"
          placeholder={EXEMPLO_TICKER[categoria.slug]}
          autoCapitalize="characters"
          autoCorrect="off"
          spellCheck={false}
          maxLength={24}
          value={campos.ticker}
          erro={erros.ticker ?? consulta.error?.message}
          ajuda={
            consulta.isPending
              ? 'Conferindo no Yahoo…'
              : consulta.data &&
                `✓ ${consulta.data.nome ?? consulta.data.ticker}, ${formatarPreco(consulta.data.preco, consulta.data.moeda)}`
          }
          onBlur={conferirTicker}
          onChange={(e) => {
            consulta.reset()
            mudar({ ticker: e.target.value })
          }}
        />
      )}

      <Campo
        rotulo="Nome"
        placeholder={rendaFixa ? 'Ex.: Tesouro Selic 2031' : undefined}
        maxLength={120}
        value={campos.nome}
        erro={erros.nome}
        onChange={(e) => mudar({ nome: e.target.value })}
      />

      {podeAcompanhar && (
        <label className="flex min-h-11 items-center gap-3">
          <input
            type="checkbox"
            className="size-5 accent-botao"
            checked={campos.acompanhar}
            onChange={(e) => mudar({ acompanhar: e.target.checked })}
          />
          Ainda não tenho, só quero acompanhar
        </label>
      )}

      {!campos.acompanhar && modo === 'mercado' && (
        <Campo
          rotulo="Quantidade"
          inputMode="decimal"
          value={campos.quantidade}
          erro={erros.quantidade}
          onChange={(e) => mudar({ quantidade: e.target.value })}
        />
      )}
      {modo === 'mercado' && (ativo || consulta.isError || criar.isError || campos.precoManual) && (
        <Campo
          rotulo={`Preço manual (${simbolo}), opcional`}
          ajuda="Enquanto estiver preenchido, vale no lugar da cotação do Yahoo."
          inputMode="decimal"
          value={campos.precoManual}
          erro={erros.precoManual}
          onChange={(e) => mudar({ precoManual: e.target.value })}
        />
      )}
      {!campos.acompanhar && modo === 'manual' && !ativo && (
        <Campo
          rotulo={`Valor atual (${simbolo})`}
          inputMode="decimal"
          value={campos.valorAtual}
          erro={erros.valorAtual}
          onChange={(e) => mudar({ valorAtual: e.target.value })}
        />
      )}

      <SeletorTags selecionadas={campos.tags} aoMudar={(tags) => mudar({ tags })} />

      <Selecao
        rotulo="Minha nota"
        ajuda="Com nota 0, o ativo não recebe sugestão de aporte."
        value={campos.nota}
        onChange={(e) => mudar({ nota: e.target.value })}
      >
        <option value="">Sem nota</option>
        {Array.from({ length: 11 }, (_, n) => (
          <option key={n} value={n}>
            {n}
          </option>
        ))}
      </Selecao>

      {rendaFixa && (
        <div className="grid grid-cols-2 gap-3">
          <Campo
            rotulo="Indexador"
            placeholder="Ex.: 110% CDI"
            maxLength={60}
            value={campos.indexador}
            onChange={(e) => mudar({ indexador: e.target.value })}
          />
          <Campo
            rotulo="Vencimento"
            placeholder="Ex.: jul/2027"
            maxLength={60}
            value={campos.vencimento}
            onChange={(e) => mudar({ vencimento: e.target.value })}
          />
        </div>
      )}

      <Campo
        rotulo={`Valor aplicado (${simbolo}), opcional`}
        inputMode="decimal"
        value={campos.valorAplicado}
        erro={erros.valorAplicado}
        onChange={(e) => mudar({ valorAplicado: e.target.value })}
      />

      <MensagemErro erro={criar.error ?? editar.error} />
      <Botao type="submit" disabled={pendente}>
        {ativo ? 'Salvar' : 'Adicionar'}
      </Botao>
      {ativo && (
        <BotaoRemover
          rotulo="Remover ativo"
          aviso={`${ativo.nome} sairá da carteira. Não dá para desfazer pelo app.`}
          pendente={pendente}
          erro={remover.error}
          aoConfirmar={() => remover.mutate(undefined, { onSuccess: aoTerminar })}
        />
      )}
    </form>
  )
}
