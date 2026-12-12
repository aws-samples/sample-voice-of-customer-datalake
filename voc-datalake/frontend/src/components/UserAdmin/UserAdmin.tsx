/**
 * @fileoverview Administration → Privacy & access → Users (7.54.00): everyone who can sign in, in ONE list (Name, Role, Way of working,
 * Flags, Status), and the one primary of the page, **Invite person** (none once the deployment has moved into default:
 * people are added, and their roles and access set, in each workspace's Members then, {@link MembersMovedNotice}).
 *
 * Everything set per person is set in that person's editor, a SideSheet (UserEditorSheet.tsx): role, way of working
 * with AI, category and source access, the fallback owner and memory reviewer flags, platform admin (platform admins
 * only), the name, the account actions and Delete. The four lists of before (users, flags, platform admins, ways of
 * working) are gone.
 *
 * Where the page is lives in its path (`/admin/access/users[/<username>|/invite]`, pages/Settings/adminPaths.ts): the host
 * passes the open item (`openItem`: a username, or `invite` for the invite dialog) and the move that opens one
 * (`onOpenItem`, null: none), so Back closes the editor and a copied link opens it. A username the list does not hold
 * opens nothing. Only visible to users in the `admins` group (the routes are admin-only server-side).
 *
 * @module components/UserAdmin
 */
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertCircle, Loader2, UserPlus } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import { usersKey } from '../../api/queryKeys'
import type { CognitoUser } from '../../api/types'
import { PEOPLE_INVITE, adminPath } from '../../pages/Settings/adminPaths'
import type { OpenItem } from '../../pages/Settings/useAdminLocation'
import { MovedNotice } from '../../workspace/MovedToDefaultNotice'
import { useDeploymentMoved } from '../../workspace/workspacesRequired'
import SavedStatus from '../SavedStatus/SavedStatus'
import CreateUserModal from './CreateUserModal'
import UserEditorSheet from './UserEditorSheet'
import { UsersCards, UsersTable } from './UserAdminComponents'

interface UserAdminProps {
  /** The person whose editor is open (their username), `invite` for the invite dialog, or null. */
  readonly openItem: string | null
  readonly onOpenItem: OpenItem
}

/**
 * Once the deployment has moved into default (the route split's Users item): a new user and a group change are
 * refused even with a workspace (the server's MEMBERS_MOVED_MESSAGE), and the deployment's category access naming none
 * is the move's 409, so the page says where they went, linking to the workspace's Members.
 */
function MembersMovedNotice() {
  const { t } = useTranslation('components')
  return (
    <MovedNotice text={t('userAdmin.movedToMembers')}>
      <Link className="btn btn-secondary btn-sm" to={adminPath({ tab: 'workspaces', section: 'members' })}>
        {t('userAdmin.openMembers')}
      </Link>
    </MovedNotice>
  )
}

function UsersList({ users, onEdit }: Readonly<{ users: readonly CognitoUser[]; onEdit: (user: CognitoUser) => void }>) {
  return (
    <>
      <UsersTable users={users} onEdit={onEdit} />
      <div className="md:hidden">
        <UsersCards users={users} onEdit={onEdit} />
      </div>
    </>
  )
}

/** Whether the deployment has moved into default; once it has, an invite link opens nothing, so it is closed, and the
 *  address and Back say nothing is open. */
function useMovedClosesInvite(openItem: string | null, onOpenItem: OpenItem): boolean {
  const moved = useDeploymentMoved()
  const inviteAfterTheMove = moved && openItem === PEOPLE_INVITE
  // In place, not a history entry of its own: Back would land on the link again and be closed again.
  useEffect(() => { if (inviteAfterTheMove) onOpenItem(null, { replace: true }) }, [inviteAfterTheMove, onOpenItem])
  return moved
}

/** The count, the last removal's word, and Invite person (none once moved: the workspace's Members invite). */
function UsersHeader({ count, notice, moved, onInvite }: Readonly<{
  count: number; notice: string | null; moved: boolean; onInvite: () => void
}>) {
  const { t } = useTranslation('components')
  return (
    // No heading of its own: the People page supplies it.
    <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-sm text-muted">{t('userAdmin.usersCount', { count })}</span>
        <SavedStatus saved={notice !== null} label={notice ?? undefined} />
      </div>
      {moved ? null : (
        <button type="button" onClick={onInvite} className="btn btn-primary flex w-full items-center justify-center gap-2 sm:w-auto">
          <UserPlus size={16} aria-hidden="true" />
          {t('userAdmin.invite')}
        </button>
      )}
    </div>
  )
}

export default function UserAdmin({ openItem, onOpenItem }: UserAdminProps) {
  const { t } = useTranslation('components')
  const queryClient = useQueryClient()
  // What the last removal did ("User deleted"), said until the next move on the page.
  const [notice, setNotice] = useState<string | null>(null)
  const { data, isLoading, error } = useQuery({ queryKey: usersKey(), queryFn: () => api.getUsers() })
  const moved = useMovedClosesInvite(openItem, onOpenItem)
  const open = (item: string | null) => {
    setNotice(null)
    onOpenItem(item)
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="animate-spin text-accent" size={32} aria-hidden="true" />
      </div>
    )
  }
  if (error) {
    return (
      <div className="flex items-center gap-2 rounded-lg bg-danger-subtle p-4 text-danger">
        <AlertCircle size={20} aria-hidden="true" />
        <span>{t('userAdmin.loadError')}</span>
      </div>
    )
  }

  const users = data?.users ?? []
  const editing = openItem === null || openItem === PEOPLE_INVITE ? undefined : users.find((user) => user.username === openItem)

  return (
    <div className="space-y-4">
      <UsersHeader count={users.length} notice={notice} moved={moved} onInvite={() => open(PEOPLE_INVITE)} />

      {moved ? <MembersMovedNotice /> : null}

      <UsersList users={users} onEdit={(user) => open(user.username)} />

      {/* Once moved a new user is refused even with a workspace: an invite link opens nothing. */}
      <CreateUserModal
        isOpen={openItem === PEOPLE_INVITE && !moved}
        onClose={() => open(null)}
        onSuccess={() => void queryClient.invalidateQueries({ queryKey: usersKey() })}
      />

      {editing === undefined ? null : (
        <UserEditorSheet key={editing.username} user={editing} onClose={() => open(null)}
          onDeleted={(said) => { onOpenItem(null); setNotice(said) }} />
      )}
    </div>
  )
}
