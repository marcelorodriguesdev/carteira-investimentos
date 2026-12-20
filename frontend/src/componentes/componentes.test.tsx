import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { Segmented } from './Segmented'
import { Sheet } from './Sheet'

beforeEach(() => {
  // O jsdom não implementa os métodos modais de <dialog>.
  HTMLDialogElement.prototype.showModal = vi.fn(function (this: HTMLDialogElement) {
    this.open = true
  })
  HTMLDialogElement.prototype.close = vi.fn(function (this: HTMLDialogElement) {
    this.open = false
  })
})
afterEach(cleanup)

it('Segmented informa a opção escolhida', () => {
  const aoMudar = vi.fn()
  const opcoes = [
    { valor: 'BRL', texto: 'R$' },
    { valor: 'USD', texto: 'US$' },
  ] as const
  render(<Segmented rotulo="Moeda" opcoes={opcoes} valor="BRL" aoMudar={aoMudar} />)
  expect(screen.getByRole<HTMLInputElement>('radio', { name: 'R$' }).checked).toBe(true)
  fireEvent.click(screen.getByRole('radio', { name: 'US$' }))
  expect(aoMudar).toHaveBeenCalledWith('USD')
})

it('Sheet abre com nome acessível, fecha e devolve a rolagem', () => {
  const aoFechar = vi.fn()
  const folha = (aberta: boolean) => (
    <Sheet titulo="Novo ativo" aberta={aberta} aoFechar={aoFechar}>
      conteúdo
    </Sheet>
  )
  const { rerender } = render(folha(true))
  const dialogo = screen.getByRole('dialog', { name: 'Novo ativo' })
  expect(document.documentElement.style.overflow).toBe('hidden')

  fireEvent.click(screen.getByText('conteúdo'))
  fireEvent.pointerDown(screen.getByText('conteúdo'))
  fireEvent.click(dialogo)
  expect(aoFechar).not.toHaveBeenCalled()
  fireEvent.pointerDown(dialogo)
  fireEvent.click(dialogo)
  fireEvent.click(screen.getByRole('button', { name: 'Fechar' }))
  expect(aoFechar).toHaveBeenCalledTimes(2)

  rerender(folha(false))
  expect(document.documentElement.style.overflow).toBe('')
})
