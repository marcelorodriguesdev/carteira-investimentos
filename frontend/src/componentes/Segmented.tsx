import { useId } from 'react'

interface Props<T extends string> {
  rotulo: string
  opcoes: readonly { valor: T; texto: string }[]
  valor: T
  aoMudar: (valor: T) => void
}

/** Grupo de rádios nativo: setas do teclado e leitor de tela funcionam sem código extra. */
export function Segmented<T extends string>({ rotulo, opcoes, valor, aoMudar }: Props<T>) {
  const nome = useId()
  const indice = opcoes.findIndex((o) => o.valor === valor)

  return (
    <fieldset
      className="relative grid rounded-xl bg-preenchimento p-0.5"
      style={{ gridTemplateColumns: `repeat(${opcoes.length}, minmax(0, 1fr))` }}
    >
      <legend className="sr-only">{rotulo}</legend>
      <span
        aria-hidden
        className="absolute inset-y-0.5 left-0.5 rounded-[10px] bg-selecionado shadow-sm transition-transform duration-300 ease-mola"
        style={{
          width: `calc((100% - 4px) / ${opcoes.length})`,
          transform: `translateX(${indice * 100}%)`,
        }}
      />
      {opcoes.map((opcao) => (
        <label
          key={opcao.valor}
          className="relative flex min-h-11 cursor-pointer items-center justify-center rounded-[10px] px-3.5 text-[0.9375rem] font-medium has-focus-visible:outline-3 has-focus-visible:outline-destaque"
        >
          <input
            type="radio"
            className="sr-only"
            name={nome}
            value={opcao.valor}
            checked={opcao.valor === valor}
            onChange={() => aoMudar(opcao.valor)}
          />
          {opcao.texto}
        </label>
      ))}
    </fieldset>
  )
}
