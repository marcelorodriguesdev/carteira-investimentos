import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { Segmented } from './Segmented'
import { Sheet } from './Sheet'

beforeEach(() => {
  // jsdom does not implement <dialog>'s modal methods.
  HTMLDialogElement.prototype.showModal = vi.fn(function (this: HTMLDialogElement) {
    this.open = true
  })
  HTMLDialogElement.prototype.close = vi.fn(function (this: HTMLDialogElement) {
    this.open = false
  })
})
afterEach(cleanup)

it('Segmented reports the chosen option', () => {
  const onChange = vi.fn()
  const options = [
    { value: 'BRL', text: 'R$' },
    { value: 'USD', text: 'US$' },
  ] as const
  render(<Segmented label="Moeda" options={options} value="BRL" onChange={onChange} />)
  expect(screen.getByRole<HTMLInputElement>('radio', { name: 'R$' }).checked).toBe(true)
  fireEvent.click(screen.getByRole('radio', { name: 'US$' }))
  expect(onChange).toHaveBeenCalledWith('USD')
})

it('Sheet opens with an accessible name, closes and restores scrolling', () => {
  const onClose = vi.fn()
  const sheet = (open: boolean) => (
    <Sheet title="Novo ativo" open={open} onClose={onClose}>
      conteúdo
    </Sheet>
  )
  const { rerender } = render(sheet(true))
  const dialog = screen.getByRole('dialog', { name: 'Novo ativo' })
  expect(document.documentElement.style.overflow).toBe('hidden')

  fireEvent.click(screen.getByText('conteúdo'))
  fireEvent.pointerDown(screen.getByText('conteúdo'))
  fireEvent.click(dialog)
  expect(onClose).not.toHaveBeenCalled()
  fireEvent.pointerDown(dialog)
  fireEvent.click(dialog)
  fireEvent.click(screen.getByRole('button', { name: 'Fechar' }))
  expect(onClose).toHaveBeenCalledTimes(2)

  rerender(sheet(false))
  expect(document.documentElement.style.overflow).toBe('')
})
