/**
 * A +1 row's writes: its author saves an edit through the board API, and an admin deletes a +1 only after
 * confirming it.
 */
import { describe, expect, it } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ADMIN, fakeBoard, fixtureBoard, fixtureRequest, fixtureSupport, renderBoard } from './feature-board-fixtures'
import type { BoardViewer } from '../../api/featureRequestsApi'

const KIM: BoardViewer = { email: 'kim@example.com', name: 'Kim', is_admin: false, pool: 'app' }
const SSO = fixtureRequest('fr_1', { title: 'Single sign-on' })
const SUPPORT = fixtureSupport('sup_2', { email: KIM.email, name: 'Kim', customer: 'Example Air' })

async function openRequest(viewer: BoardViewer) {
  const board = fakeBoard(viewer, [SSO], { fr_1: [SUPPORT] }, { board: fixtureBoard('sales', { paused: false }) })
  renderBoard(board.api, '/feature-requests/sales-board?request=fr_1', 'app', 'sales-board')
  const dialog = within(await screen.findByRole('dialog', { name: 'Single sign-on' }))
  await dialog.findByText('Example Air')
  return { api: board.api, dialog, user: userEvent.setup() }
}

/** The +1's author, in its editor. */
async function editAsAuthor() {
  const opened = await openRequest(KIM)
  await opened.user.click(opened.dialog.getByRole('button', { name: 'Edit the support for Example Air' }))
  return opened
}

describe('SupportRow writes', () => {
  it('saves its author’s edit of the +1 and closes the editor', async () => {
    const { api, dialog, user } = await editAsAuthor()
    await user.click(dialog.getByRole('button', { name: 'Save' }))
    await waitFor(() => { expect(api.updateSupport).toHaveBeenCalledTimes(1) })
    expect(api.updateSupport).toHaveBeenCalledWith('fr_1', 'sup_2', expect.objectContaining({ name: 'Kim' }))
    await waitFor(() => { expect(dialog.queryByRole('button', { name: 'Save' })).not.toBeInTheDocument() })
  })

  it('closes the editor without a write on Cancel', async () => {
    const { api, dialog, user } = await editAsAuthor()
    await user.click(dialog.getByRole('button', { name: 'Cancel' }))
    expect(dialog.getByRole('button', { name: 'Edit the support for Example Air' })).toBeInTheDocument()
    expect(api.updateSupport).not.toHaveBeenCalled()
  })

  it('deletes a +1 for an admin only once the deletion is confirmed', async () => {
    const { api, dialog, user } = await openRequest(ADMIN)
    await user.click(dialog.getByRole('button', { name: 'Delete the support for Example Air' }))
    const confirm = within(await screen.findByRole('dialog', { name: 'Delete this support?' }))
    expect(api.deleteSupport).not.toHaveBeenCalled()
    await user.click(confirm.getByRole('button', { name: 'Delete' }))
    await waitFor(() => { expect(api.deleteSupport).toHaveBeenCalledWith('fr_1', 'sup_2') })
  })
})
