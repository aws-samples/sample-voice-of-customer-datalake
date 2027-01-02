/**
 * @fileoverview A request's own edit in its detail dialog: its reporter (or an admin) edits the title and
 * description in place, Save sends both trimmed and closes the form, Save waits for a title and, on a
 * board whose template asks for one, a description, and Cancel writes nothing. A detail that cannot be
 * read says so and reads it again on "Try again".
 */
import { describe, expect, it, vi } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ADMIN, APP_USER, BOARD_USER, fakeBoard, fixtureRequest, renderBoard } from './feature-board-fixtures'
import type { BoardViewer } from '../../api/featureRequestsApi'

const DETAIL_PATH = '/feature-requests/sales-feature-requests/fr_1'

/** Reported by the app user, with no +1 yet. */
const REQUEST = fixtureRequest('fr_1', { title: 'Single sign-on', reporter_email: APP_USER.email })

/** The request's dialog open for `viewer`, once its detail has loaded. */
async function openDetail(viewer: BoardViewer = APP_USER) {
  const user = userEvent.setup()
  const board = fakeBoard(viewer, [REQUEST])
  renderBoard(board.api, DETAIL_PATH)
  const dialog = within(await screen.findByRole('dialog', { name: 'Single sign-on' }))
  await dialog.findByText('What the customer needs')
  return { user, board, dialog }
}

/** The dialog with its request's edit form open. */
async function openEditForm() {
  const opened = await openDetail()
  await opened.user.click(opened.dialog.getByRole('button', { name: 'Edit' }))
  const title = opened.dialog.getByRole('textbox', { name: /^Title/ })
  const description = opened.dialog.getByRole('textbox', { name: /^Description/ })
  return { ...opened, title, description, save: () => opened.dialog.getByRole('button', { name: 'Save' }) }
}

describe('editing a request in its detail', () => {
  it('opens the form with the request\'s title and description', async () => {
    const { title, description } = await openEditForm()
    expect(title).toHaveValue('Single sign-on')
    expect(description).toHaveValue('What the customer needs')
  })

  it('saves the trimmed title and description, then closes the form', async () => {
    const { user, board, dialog, title, save } = await openEditForm()
    await user.clear(title)
    await user.type(title, '  Single sign-on for staff  ')
    await user.click(save())
    await waitFor(() => expect(board.api.updateRequest).toHaveBeenCalledWith('fr_1', {
      title: 'Single sign-on for staff', description: 'What the customer needs',
    }))
    expect(await dialog.findByRole('button', { name: 'Edit' })).toBeInTheDocument()
  })

  it('keeps Save off while the title is blank', async () => {
    const { user, title, save } = await openEditForm()
    await user.clear(title)
    expect(save()).toBeDisabled()
  })

  it('keeps Save off while a description the board asks for is blank', async () => {
    const { user, description, save } = await openEditForm()
    await user.clear(description)
    expect(save()).toBeDisabled()
  })

  it('closes the form on Cancel without a write', async () => {
    const { user, board, dialog } = await openEditForm()
    await user.click(dialog.getByRole('button', { name: 'Cancel' }))
    expect(dialog.getByRole('button', { name: 'Edit' })).toBeInTheDocument()
    expect(dialog.queryByRole('textbox', { name: /^Title/ })).not.toBeInTheDocument()
    expect(board.api.updateRequest).not.toHaveBeenCalled()
  })

  it('offers an admin the edit of someone else\'s request', async () => {
    const { dialog } = await openDetail(ADMIN)
    expect(dialog.getByRole('button', { name: 'Edit' })).toBeInTheDocument()
  })

  it('offers no edit to someone signed in without an email', async () => {
    const { dialog } = await openDetail({ ...BOARD_USER, email: '' })
    expect(dialog.queryByRole('button', { name: 'Edit' })).not.toBeInTheDocument()
  })
})

describe('a request detail that cannot be read', () => {
  it('says so and reads it again on Try again', async () => {
    const user = userEvent.setup()
    const board = fakeBoard(APP_USER, [REQUEST])
    vi.mocked(board.api.getRequest).mockRejectedValue(new Error('API Error: 500'))
    renderBoard(board.api, DETAIL_PATH)
    expect(await screen.findByText('This request could not be loaded.')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    await waitFor(() => expect(board.api.getRequest).toHaveBeenCalledTimes(2))
  })
})
