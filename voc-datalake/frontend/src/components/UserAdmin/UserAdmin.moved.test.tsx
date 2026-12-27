/**
 * Administration → Privacy & access → Users once the deployment has moved into default (the route split's Users item,
 * (e4), a precondition of lifting `run --apply`). After the move the server refuses a new user and a group change even
 * with a workspace (409 `moved_into_default`, MEMBERS_MOVED_MESSAGE: "add people and change their roles in the
 * workspace's Members settings"), and a category access save of the deployment's row naming no workspace is the move's
 * 409 `workspace_required`. So the page says where that went, linking to the workspace's Members, and offers none of
 * the three; an edit of the name, the flags, platform admin and the account actions stay (shared or exempt).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { act, screen, waitFor, within } from '@testing-library/react'
import { TestRouter } from '@test/TestRouter'
import type { CognitoUser } from '../../api/types'
import type { OpenItem } from '../../pages/Settings/useAdminLocation'
import { setDeploymentMoved } from '../../workspace/workspacesRequired'
import { mount, personRow, primeUserClient } from './userAdmin-sheet-fixtures'

const client = await vi.hoisted(async () => (await import('./userAdmin-sheet-fixtures')).createUserClientMock())
vi.mock('../../api/client', () => client.module)
vi.mock('../../store/authStore', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../store/authStore')>(), useIsPlatformAdmin: () => false,
}))

const { default: UserAdmin } = await import('./UserAdmin')

const RAE = personRow('rae', { given_name: 'Rae', family_name: 'Quill', groups: ['admins'] })
const REASON = "A workspace's admins change it in its Members settings."

function renderMoved(openItem: string | null = null, users: readonly CognitoUser[] = [RAE]) {
  primeUserClient(client, users)
  act(() => setDeploymentMoved(true))
  const onOpenItem = vi.fn<OpenItem>()
  const user = mount(
    <TestRouter initialEntries={['/admin/access/users']}>
      <UserAdmin openItem={openItem} onOpenItem={onOpenItem} />
    </TestRouter>,
  )
  return { user, onOpenItem }
}

const editor = () => screen.findByRole('dialog', { name: 'Edit Rae Quill' })

afterEach(() => act(() => setDeploymentMoved(false)))

describe('Users once the deployment has moved into default', () => {
  it("says a workspace's admins add people and set roles and access in its Members, linking there", async () => {
    renderMoved()
    expect(await screen.findByRole('note')).toHaveTextContent(
      "Since this deployment moved into its default workspace, a workspace's admins add people, change their roles and set their category access in its Members settings.")
    expect(screen.getByRole('link', { name: 'Open Members' })).toHaveAttribute('href', '/admin/workspaces/members')
  })

  it('offers no Invite, and an invite link opens no dialog', async () => {
    renderMoved('invite')
    await screen.findByRole('note')
    expect([screen.queryByRole('button', { name: /Invite/ }), screen.queryByRole('dialog')]).toStrictEqual([null, null])
  })

  it('closes an invite link in place, so the address says nothing is open and Back skips it', async () => {
    const { onOpenItem } = renderMoved('invite')
    await waitFor(() => expect(onOpenItem).toHaveBeenCalledWith(null, { replace: true }))
  })

  it("shows a person's role without changing it, its reason as its description", async () => {
    renderMoved('rae')
    const role = within(await editor()).getByRole('combobox', { name: 'Role' })
    const describedBy = role.getAttribute('aria-describedby') ?? ''
    expect([role.hasAttribute('disabled'), document.getElementById(describedBy)?.textContent]).toStrictEqual([true, REASON])
  })

  it('offers no Change access, saying where access is set', async () => {
    const sheet = within(await (renderMoved('rae'), editor()))
    expect([sheet.queryByRole('button', { name: /Change access/ }), sheet.getAllByText(REASON).length]).toStrictEqual([null, 2])
  })

  // A pin (green on the base too): what the server keeps after the move stays offered.
  it('keeps the name, the flags and the account actions, each usable', async () => {
    const sheet = within(await (renderMoved('rae'), editor()))
    expect(sheet.getAllByRole('heading', { level: 3 }).map((heading) => heading.textContent)).toStrictEqual([
      'Role', 'Way of working with AI', 'Category and source access', 'Memory and ownership', 'Name', 'Account',
    ])
    const usable = [sheet.getByRole('checkbox', { name: 'Memory reviewer' }), sheet.getByRole('button', { name: /Reset password/ }),
      sheet.getByRole('button', { name: /Disable/ })].map((control) => control.hasAttribute('disabled'))
    expect(usable).toStrictEqual([false, false, false])
  })
})
