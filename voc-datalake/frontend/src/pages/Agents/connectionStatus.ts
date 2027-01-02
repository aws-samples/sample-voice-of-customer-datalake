/**
 * @fileoverview Agents → Connections as a state (7.52.00, ux-agents-redesign part 1 §2.6 and part 2 S4), pure: how the
 * connections group under the deployment's GitHub Apps, each repository row's one primary action, each App's, and the
 * page's status line. The table "One primary per state" in order, the first that matches wins:
 *
 * | State | Primary | Where |
 * |---|---|---|
 * | No App, no connection | Create the App on GitHub | the hero (the page's one `btn-primary`) |
 * | App made, not installed | Install on GitHub | the App's header |
 * | A check finds repositories no longer covered | Reinstall on GitHub | the App's header (a warn banner) |
 * | Credential missing | Store the key | the row (its Edit dialog) |
 * | GitLab token expired or within 14 days of it (8.00.00: the rotation reminder; 30 before) | Replace token | the row (its Edit dialog) |
 * | Fine-grained token not set, expired or within 14 days of it | Replace token | the row (the token dialog) |
 * | CI not attested | Attest CI | the row |
 * | The `voc-agent` label couldn't be created (7.50.02) | Create label | the row (the App's check tries again) |
 * | All healthy | none: Check now (secondary) in the header refreshes every App | — |
 *
 * A connection made through one of the deployment's Apps (`app_reference`) has no key of its own (the App's is stored
 * once): its missing credential is the App's to fix, never "Store the key" on the row.
 *
 * Since 7.57.00 a read-only public repository (`public_read`) is in a card of its own (PublicRepositories.tsx): nothing
 * is written to it, so it has no CI to attest and no row primary; a fork connection (`fork`, the App installed on a
 * person's fork) is a row of its App like any other, its CI attested before the agents push to the fork.
 *
 * Since 7.60.00 a public repository connected with a person's fine-grained token (`fine_grained`) is in a card of its
 * own too ("Fine-grained tokens"): its rows have the token's line and the CI attestation like any written-to row, and
 * Replace token from 14 days before the token expires (tokenConnectionRules.ts; a GitLab token too since 8.00.00).
 *
 * @module pages/Agents/connectionStatus
 */
import { isCiAttested, isPublicRead, isTokenConnection } from '../../api/engineeringConnectionsApi'
import { EXPIRY_WARNING_DAYS, tokenExpiry } from './connectionRules'
import { tokenState } from './tokenConnectionRules'
import type { EngineeringConnection } from '../../api/engineeringConnectionsApi'
import type { GitHubApp, InstallationCheck } from '../../api/githubAppsApi'
import type { ConnectionIssues, IssuesSourceView } from '../../api/issuesSourceApi'

/** A repository row's one action, or none (healthy). */
export type RowPrimary = 'storeKey' | 'replaceToken' | 'attest' | 'createLabel' | null

/** An App header's one action, or none. */
export type AppPrimary = 'install' | 'reinstall' | null

/** One App and the connections made through it, in the list's order. */
export interface AppGroupOf {
  readonly app: GitHubApp
  readonly connections: readonly EngineeringConnection[]
}

/** The page's connections as its cards show them. */
export interface ConnectionGroups {
  readonly apps: readonly AppGroupOf[]
  /** A pasted App key's, a GitLab token's, or one made through an App this deployment no longer lists. */
  readonly others: readonly EngineeringConnection[]
  /** (7.57.00) The public repositories read only, whatever App reads them. */
  readonly publicRead: readonly EngineeringConnection[]
  /** (7.60.00) The repositories connected with a person's fine-grained token. */
  readonly tokens: readonly EngineeringConnection[]
}

/** A connection made through one of the deployment's GitHub Apps: its key is the App's, its issues follow it. */
export const viaApp = (connection: EngineeringConnection): boolean =>
  connection.host === 'github' && connection.credential.kind === 'app_reference'

/** Each App with the connections made through it (by the App's id), and every other connection apart. */
export function groupConnections(connections: readonly EngineeringConnection[], apps: readonly GitHubApp[]): ConnectionGroups {
  const listed = new Set(apps.map((app) => app.app_id))
  const ownApp = (connection: EngineeringConnection): string | null =>
    viaApp(connection) && connection.credential.app_id !== null && listed.has(connection.credential.app_id)
      ? connection.credential.app_id : null
  const written = connections.filter((connection) => !isPublicRead(connection) && !isTokenConnection(connection))
  return {
    apps: apps.map((app) => ({ app, connections: written.filter((connection) => ownApp(connection) === app.app_id) })),
    others: written.filter((connection) => ownApp(connection) === null),
    publicRead: connections.filter(isPublicRead),
    tokens: connections.filter(isTokenConnection),
  }
}

/** The view's word on one connection's issues, when it names it. */
export function issuesOf(view: IssuesSourceView | undefined, connectionId: string): ConnectionIssues | undefined {
  return view?.connections.find((entry) => entry.connection_id === connectionId)
}

/** The row's one primary (the module's table, repository rows), as of `today` (`YYYY-MM-DD`, UTC). */
export function rowPrimary(connection: EngineeringConnection, issues: ConnectionIssues | undefined, today: string): RowPrimary {
  if (isPublicRead(connection)) return null
  const credential = credentialPrimary(connection, today)
  if (credential !== null) return credential
  if (!isCiAttested(connection)) return 'attest'
  if (viaApp(connection) && issues?.label === 'failed') return 'createLabel'
  return null
}

/** The credential's action, the table's first rows: a fine-grained token to replace (7.60.00), a key to store, a GitLab
 *  token past or near its expiry; null when the credential is fine. */
function credentialPrimary(connection: EngineeringConnection, today: string): RowPrimary {
  if (isTokenConnection(connection)) return tokenToReplace(connection) ? 'replaceToken' : null
  if (!connection.credential.set) return viaApp(connection) ? null : 'storeKey'
  if (connection.host !== 'gitlab') return null
  const expiry = tokenExpiry(connection.credential.expires_at, today)
  return expiry.state === 'soon' || expiry.state === 'expired' ? 'replaceToken' : null
}

/** A fine-grained token not set, past its expiry, within its warning, or whose expiry is not known. */
function tokenToReplace(connection: EngineeringConnection): boolean {
  return !connection.credential.set || tokenState(connection.credential.expires_in_days) !== 'ok'
}

/** The fine-grained token connections whose row asks for Replace token (`tokenToReplace`), in their order: what
 *  Administration's "Needs attention" counts and its Engineering agents tab lists (7.60.00 on 7.59.00). */
export function tokensToReplace(connections: readonly EngineeringConnection[]): EngineeringConnection[] {
  return connections.filter((connection) => isTokenConnection(connection) && tokenToReplace(connection))
}

/** A token's days left within the rotation reminder (0 or fewer: expired); never one whose expiry is not known. */
const dueForRotation = (days: number | null): boolean => days !== null && days <= EXPIRY_WARNING_DAYS

/**
 * (8.00.00) The GitLab connections whose project access token is due for rotation: within the reminder's 14 days of its
 * expiry, or past it (the server's `expires_in_days`, as readiness's `write_token` reads it), in their order: what
 * Administration's "Needs attention" counts beside the fine-grained tokens. No email: this, the row and readiness say
 * it.
 */
export function gitlabTokensToRotate(connections: readonly EngineeringConnection[]): EngineeringConnection[] {
  return connections.filter((connection) => connection.host === 'gitlab' && connection.credential.set
    && dueForRotation(connection.credential.expires_in_days))
}

/** The App's one primary: installed nowhere yet, or a check this session found repositories it no longer covers. */
export function appPrimary(app: GitHubApp, check: InstallationCheck | null | undefined): AppPrimary {
  if (app.connections.length === 0) return 'install'
  return (check?.missing.length ?? 0) > 0 ? 'reinstall' : null
}

/** The status line's facts: whether anything waits for an administrator, and what the line says. */
export interface ConnectionsSummary {
  /** Nothing connected: no App and no connection (the hero shows instead of a status line). */
  readonly empty: boolean
  /** A row or an App has a primary action: the line's chip says "Needs attention". */
  readonly attention: boolean
  /** Each App with connections: how many repositories go through it. */
  readonly through: readonly { readonly slug: string; readonly count: number }[]
  /** Connections outside every listed App. */
  readonly others: number
  /** (7.57.00) Public repositories read only. */
  readonly publicRead: number
  /** (7.60.00) Repositories connected with a fine-grained token. */
  readonly tokens: number
  /** Connections whose CI is not attested yet (the agents push nothing to them). */
  readonly ciNeeded: number
  /** The deployment's GitHub Issues source reads at least one repository. */
  readonly issuesRead: boolean
}

export function connectionsSummary(input: Readonly<{
  connections: readonly EngineeringConnection[]
  apps: readonly GitHubApp[]
  issues: IssuesSourceView | undefined
  checks: ReadonlyMap<string, InstallationCheck>
  today: string
}>): ConnectionsSummary {
  const { connections, apps, issues, checks, today } = input
  const groups = groupConnections(connections, apps)
  const rowsWait = connections.some((connection) => rowPrimary(connection, issuesOf(issues, connection.connection_id), today) !== null)
  const appsWait = apps.some((app) => appPrimary(app, checks.get(app.app_id)) !== null)
  return {
    empty: connections.length === 0 && apps.length === 0,
    attention: rowsWait || appsWait,
    through: groups.apps.filter((group) => group.connections.length > 0)
      .map((group) => ({ slug: group.app.slug, count: group.connections.length })),
    others: groups.others.length,
    publicRead: groups.publicRead.length,
    tokens: groups.tokens.length,
    ciNeeded: connections.filter((connection) => !isPublicRead(connection) && !isCiAttested(connection)).length,
    issuesRead: issues?.connections.some((entry) => entry.reading) ?? false,
  }
}
