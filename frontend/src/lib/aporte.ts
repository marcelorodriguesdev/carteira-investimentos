import Decimal from 'decimal.js'
import { formatarDinheiro, lerDecimal } from './formato'

/** Campo vazio vale zero; null quando o texto não é um valor. */
export const lerValor = (texto: string) => (texto.trim() === '' ? '0' : lerDecimal(texto, 2))

export function somarValores(textos: string[]) {
  return textos.reduce((soma, t) => soma.plus(lerValor(t) ?? 0), new Decimal(0))
}

/** Compara a soma das linhas com o valor do aporte. */
export function descreverDiferenca(soma: Decimal, aporte: string) {
  const diferenca = new Decimal(aporte).minus(soma)
  if (diferenca.isZero()) return null
  const valor = formatarDinheiro(diferenca.abs(), 'BRL')
  return diferenca.gt(0) ? `${valor} sem destino` : `${valor} acima do aporte`
}

/**
 * Chave que evita registrar o mesmo aporte duas vezes: repetir o envio usa a mesma chave;
 * mudar qualquer coisa gera outra.
 */
export function criarChaveiro(gerar: () => string = () => crypto.randomUUID()) {
  let ultimo: { conteudo: string; chave: string } | null = null
  return {
    chaveDe(dados: unknown) {
      const conteudo = JSON.stringify(dados)
      if (ultimo?.conteudo !== conteudo) ultimo = { conteudo, chave: gerar() }
      return ultimo.chave
    },
    /** Depois de gravado, um aporte igual é outro aporte. */
    esquecer() {
      ultimo = null
    },
  }
}
