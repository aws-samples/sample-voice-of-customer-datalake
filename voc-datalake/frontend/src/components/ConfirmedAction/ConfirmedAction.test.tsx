/**
 * @fileoverview Tests for ConfirmedAction: the button opens the confirmation, Confirm runs the mutation and the
 * confirmation closes once it settles, Cancel runs nothing, and a pending or disabled action cannot be asked.
 */
import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import ConfirmedAction from './ConfirmedAction'

const CONFIRM = { title: 'Start?', message: 'It runs once.', confirmLabel: 'Go', cancelLabel: 'Cancel' }

/** A mutation whose run settles at once, or never (`settles: false`). */
function fakeMutation({ isPending = false, settles = true } = {}) {
  const mutate = vi.fn((_variables: undefined, options: { readonly onSettled: () => void }) => {
    if (settles) options.onSettled()
  })
  return { mutate, isPending }
}

describe('ConfirmedAction', () => {
  it('asks first', async () => {
    const user = userEvent.setup()
    render(<ConfirmedAction mutation={fakeMutation()} label="Start" buttonClassName="btn" status={null} confirm={CONFIRM} />)
    expect(screen.queryByText('It runs once.')).toBeNull()
    await user.click(screen.getByRole('button', { name: 'Start' }))
    expect(screen.getByText('It runs once.')).toBeInTheDocument()
  })

  it('runs on Confirm and closes the confirmation once the run settles', async () => {
    const user = userEvent.setup()
    const mutation = fakeMutation()
    render(<ConfirmedAction mutation={mutation} label="Start" buttonClassName="btn" status="Started" confirm={CONFIRM} />)
    await user.click(screen.getByRole('button', { name: 'Start' }))
    await user.click(screen.getByRole('button', { name: 'Go' }))
    expect(mutation.mutate).toHaveBeenCalledTimes(1)
    expect(screen.queryByText('It runs once.')).toBeNull()
    expect(screen.getByRole('status')).toHaveTextContent('Started')
  })

  it('keeps the confirmation open while the run has not settled', async () => {
    const user = userEvent.setup()
    const mutation = fakeMutation({ settles: false })
    render(<ConfirmedAction mutation={mutation} label="Start" buttonClassName="btn" status={null} confirm={CONFIRM} />)
    await user.click(screen.getByRole('button', { name: 'Start' }))
    await user.click(screen.getByRole('button', { name: 'Go' }))
    expect(screen.getByText('It runs once.')).toBeInTheDocument()
  })

  it('runs nothing on Cancel', async () => {
    const user = userEvent.setup()
    const mutation = fakeMutation()
    render(<ConfirmedAction mutation={mutation} label="Start" buttonClassName="btn" status={null} confirm={CONFIRM} />)
    await user.click(screen.getByRole('button', { name: 'Start' }))
    await user.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(mutation.mutate).not.toHaveBeenCalled()
    expect(screen.queryByText('It runs once.')).toBeNull()
  })

  it('is off while pending, and off when disabled, with the note it names', () => {
    const { rerender } = render(<ConfirmedAction mutation={fakeMutation({ isPending: true })} label="Start"
      buttonClassName="btn" status={null} confirm={CONFIRM} />)
    expect(screen.getByRole('button', { name: 'Start' })).toBeDisabled()
    rerender(<ConfirmedAction mutation={fakeMutation()} label="Start" buttonClassName="btn" status={null} confirm={CONFIRM}
      disabled describedBy="why" note={<p id="why">Not yet</p>} />)
    const button = screen.getByRole('button', { name: 'Start' })
    expect(button).toBeDisabled()
    expect(button).toHaveAccessibleDescription('Not yet')
  })
})
