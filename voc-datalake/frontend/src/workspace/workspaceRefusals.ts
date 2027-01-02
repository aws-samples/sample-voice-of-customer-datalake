/**
 * @fileoverview The server's refusals of the members, plugins, brand, platform console and platform-admin writes,
 * as the message key each one shows (`common:workspaces.errors.*`, in every locale).
 *
 * A status alone cannot tell them apart (two different 409s: the last admin, a membership changed meanwhile), so a
 * row may also name the server's exact reason (`error` of the body, `serverReason`). Those texts are the constants
 * of lambda/shared/workspace_members.py, workspace_plugin_settings.py, platform_workspaces.py, user_admin_guard.py
 * and users_handler.py; `workspaceRefusals.lockstep.test.ts` fails when one changes on one side only. A refusal no
 * row names shows the
 * generic message, with the server's own reason when it gave one. The rename's and the delete's texts are
 * workspace_rename.py's and workspace_deletes.py's.
 *
 * @module workspace/workspaceRefusals
 */
import { apiErrorStatus } from '../api/apiErrorStatus'
import { serverReason } from '../lib/errors'

export interface Refusal {
  readonly status: number
  /** The server's reason, when the status is shared with another refusal. */
  readonly reason?: string
  readonly messageKey: string
}

/** The refusals of `/me/workspaces/current/members` (workspace_members.py, workspace.py). */
export const MEMBER_REFUSALS: readonly Refusal[] = [
  { status: 409, reason: 'A workspace needs an admin: make another member an admin first', messageKey: 'common:workspaces.errors.lastAdmin' },
  { status: 409, reason: 'The membership changed meanwhile: reload the members and try again', messageKey: 'common:workspaces.errors.changedMeanwhile' },
  { status: 409, reason: 'That person is already a member of this workspace', messageKey: 'common:workspaces.errors.alreadyMember' },
  { status: 409, reason: 'More than one account has this email: ask a platform admin to resolve it', messageKey: 'common:workspaces.errors.ambiguousEmail' },
  { status: 409, reason: 'An account already uses this email under another spelling: add it as that account writes it', messageKey: 'common:workspaces.errors.emailElsewhere' },
  { status: 403, reason: 'You are no longer an admin of this workspace', messageKey: 'common:workspaces.errors.noLongerAdmin' },
  {
    status: 403,
    reason: 'This email has no account yet: only a deployment administrator can create one, as accounts belong to the whole deployment',
    messageKey: 'common:workspaces.errors.newAccountAdminsOnly',
  },
  { status: 403, messageKey: 'common:workspaces.errors.notWorkspaceAdmin' },
  { status: 404, reason: 'Member not found', messageKey: 'common:workspaces.errors.memberGone' },
  { status: 404, messageKey: 'common:workspaces.errors.workspaceGone' },
]

/** The refusals of `POST /platform/workspaces` (platform_workspaces.py, workspaces_handler.py). */
export const PLATFORM_REFUSALS: readonly Refusal[] = [
  { status: 409, reason: 'That slug is taken: choose another', messageKey: 'common:workspaces.errors.slugTaken' },
  { status: 403, messageKey: 'common:workspaces.errors.notPlatformAdmin' },
]

/** The refusals of `PUT /users/{username}/platform-admin` (user_admin_guard.py, users_handler.py). */
export const PLATFORM_ADMIN_REFUSALS: readonly Refusal[] = [
  {
    status: 409,
    reason: 'This is the last enabled platform admin: make another administrator a platform admin first.',
    messageKey: 'common:workspaces.errors.lastPlatformAdmin',
  },
  {
    status: 400,
    reason: 'Only an administrator can be a platform admin: make the user an administrator first',
    messageKey: 'common:workspaces.errors.grantNeedsAdmin',
  },
  { status: 403, messageKey: 'common:workspaces.errors.notPlatformAdmin' },
  { status: 404, messageKey: 'common:workspaces.errors.userGone' },
]

/** The server's reason when a run in a workspace (Run now, a scraper's run) names a plugin the workspace has not
 *  enabled (`PLUGIN_NOT_ENABLED`, workspace_plugin_settings.py `require_plugin_enabled`). */
export const PLUGIN_NOT_ENABLED = 'Enable this plugin for the workspace first'

/** Whether a failed run is the server saying the workspace has not enabled the plugin (and not another refusal):
 *  the run's own panel or card then says `common:workspaces.errors.pluginNotEnabled`. */
export function isPluginNotEnabled(error: unknown): boolean {
  return apiErrorStatus(error) === 409 && serverReason(error) === PLUGIN_NOT_ENABLED
}

/** A paused trial's refusal of a plugin's enable or a form put live (`TRIAL_PAUSED`, lambda/shared/trial_state.py). */
export const TRIAL_PAUSED = 'This trial workspace is paused: a platform admin extends or converts it to turn its plugins and forms back on. Nothing was deleted, and reads and the export still work'

/** The refusals of `PUT /me/workspaces/current/plugins/{plugin_id}` (workspace_plugin_settings.py, workspace.py). */
export const PLUGIN_REFUSALS: readonly Refusal[] = [
  { status: 409, reason: "The workspace's plugins changed meanwhile: reload them and try again", messageKey: 'common:workspaces.errors.pluginsChangedMeanwhile' },
  { status: 409, reason: TRIAL_PAUSED, messageKey: 'common:workspaces.trial.pausedPlugins' },
  { status: 403, reason: 'You are no longer an admin of this workspace', messageKey: 'common:workspaces.errors.noLongerAdmin' },
  { status: 403, messageKey: 'common:workspaces.errors.notWorkspaceAdmin' },
  { status: 404, reason: 'Plugin not found', messageKey: 'common:workspaces.errors.pluginGone' },
  { status: 404, messageKey: 'common:workspaces.errors.workspaceGone' },
]

/** The refusals of `POST /platform/workspaces/{ws}/trial/extend` and `…/convert` (lambda/shared/trials.py, 7.71.00). */
export const TRIAL_REFUSALS: readonly Refusal[] = [
  { status: 409, reason: 'This trial was converted: it is a regular workspace now, with no end', messageKey: 'common:workspaces.trial.errors.converted' },
  { status: 409, reason: 'The trial changed meanwhile: reload it and try again', messageKey: 'common:workspaces.trial.errors.changed' },
  { status: 404, reason: 'Trial not found', messageKey: 'common:workspaces.trial.errors.notFound' },
  { status: 403, messageKey: 'common:workspaces.errors.notPlatformAdmin' },
]

/** The refusals of the export's start and link (`POST /me/workspaces/current/export[/link]`, workspaces_handler.py). */
export const EXPORT_REFUSALS: readonly Refusal[] = [
  { status: 409, reason: 'An export of this workspace is already running: wait for it to finish, then start another', messageKey: 'common:workspaces.errors.exportRunning' },
  { status: 409, reason: 'An erasure is running in this workspace: start the export when it ends', messageKey: 'common:workspaces.errors.exportErasureRunning' },
  { status: 409, reason: 'No export can be downloaded: the newest is not completed, or its 7 days are over. Start a new export', messageKey: 'common:workspaces.errors.exportNotDownloadable' },
  { status: 403, messageKey: 'common:workspaces.errors.notWorkspaceAdmin' },
  { status: 404, messageKey: 'common:workspaces.errors.workspaceGone' },
]

/** The refusals of `PUT /me/workspaces/current` (workspace_rename.py, platform_workspaces.py, workspace.py). */
export const RENAME_REFUSALS: readonly Refusal[] = [
  { status: 409, reason: 'The workspace changed meanwhile: reload and try again', messageKey: 'common:workspaces.errors.renameChangedMeanwhile' },
  { status: 403, reason: 'You are no longer an admin of this workspace', messageKey: 'common:workspaces.errors.noLongerAdmin' },
  { status: 403, messageKey: 'common:workspaces.errors.notWorkspaceAdmin' },
  { status: 404, messageKey: 'common:workspaces.errors.workspaceGone' },
]

/**
 * The refusals of `POST /me/workspaces/current/delete` (workspace_deletes.py, workspaces_handler.py). A reason the
 * server refused (no reason given, too long, personal data in it: shared/legal_basis.py) is said in its own words.
 * The 500 after the workspace was marked `deleting` says who can act on it now.
 */
export const DELETE_REFUSALS: readonly Refusal[] = [
  { status: 400, reason: "Type the workspace's slug exactly to confirm the delete", messageKey: 'common:workspaces.errors.deleteSlugMismatch' },
  { status: 409, reason: 'An export of this workspace is running: wait for it to finish, then delete the workspace', messageKey: 'common:workspaces.errors.deleteExportRunning' },
  { status: 409, reason: 'An erasure is running in this workspace: delete the workspace when it ends', messageKey: 'common:workspaces.errors.deleteErasureRunning' },
  { status: 409, reason: 'The workspace changed while the delete was being requested. Reload and try again', messageKey: 'common:workspaces.errors.deleteChangedMeanwhile' },
  {
    status: 409,
    reason: "This workspace can't be deleted yet. It holds the data moved in when workspaces were turned on, and the original copies are kept until the move's cleanup has checked them. Ask a platform admin",
    messageKey: 'common:workspaces.errors.deleteMarkedDefaultKept',
  },
  {
    status: 409,
    reason: "Workspaces can't be deleted right now: the record of this deployment's move into workspaces is unreadable. Ask a platform admin to check it",
    messageKey: 'common:workspaces.errors.deleteMarkUnreadable',
  },
  {
    status: 409,
    reason: "This workspace is still being set up by the deployment's move into workspaces: it can be deleted once that move opens it to writes",
    messageKey: 'common:workspaces.errors.deleteStillMigrating',
  },
  { status: 403, reason: 'Deleting a workspace is not available in this deployment', messageKey: 'common:workspaces.errors.deleteUnavailable' },
  { status: 403, messageKey: 'common:workspaces.errors.notWorkspaceAdmin' },
  { status: 404, messageKey: 'common:workspaces.errors.workspaceGone' },
  {
    status: 500,
    reason: 'The workspace is marked for deletion, but its delete could not start. Ask a platform admin to cancel or resume it.',
    messageKey: 'common:workspaces.errors.deleteNotStarted',
  },
]

/** The refusals of `PUT /settings/brand` inside a workspace (`require_settings_admin`, request_workspace.py). */
export const BRAND_REFUSALS: readonly Refusal[] = [
  { status: 403, messageKey: 'common:workspaces.errors.notBrandAdmin' },
  { status: 404, messageKey: 'common:workspaces.errors.workspaceGone' },
]

/** The refusals of `PUT /settings/brand` without a workspace: the deployment's `admins` only (shared/api.py). */
export const DEPLOYMENT_BRAND_REFUSALS: readonly Refusal[] = [
  { status: 403, messageKey: 'common:workspaces.errors.notDeploymentAdmin' },
]

/** What to show for a failed write: a message key, and the server's reason for the generic message. */
interface RefusalMessage {
  readonly messageKey: string
  readonly reason: string | null
}

/** The first row of `table` that matches the error's status (and reason, when the row names one); else generic. */
export function workspaceRefusalMessage(error: unknown, table: readonly Refusal[]): RefusalMessage {
  const status = apiErrorStatus(error)
  const reason = serverReason(error)
  const row = table.find((entry) => entry.status === status && (entry.reason === undefined || entry.reason === reason))
  if (row !== undefined) return { messageKey: row.messageKey, reason: null }
  return reason === null
    ? { messageKey: 'common:workspaces.errors.generic', reason }
    : { messageKey: 'common:workspaces.errors.genericWithReason', reason }
}
