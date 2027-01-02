/**
 * @fileoverview The SPA side of the user-administration write tools — `create_user`, `create_users`,
 * `update_user`, `set_user_access` — and the pure builders their cards and executors share, so the card shows
 * exactly what is saved.
 *
 * The argument schemas, limits and patterns are the stream Lambda's own
 * (`@stream/assistant/tools/client/user-schemas`; the registry parses each card with them), which mirror the routes
 * (`lambda/api/users_handler.py`, `lambda/shared/category_access.py`, `category_config.py`, the source-profile id
 * rule): `userSchemas.lockstep.test.ts` holds them to the Python. The routes re-validate everything (configured
 * category names and source ids included).
 *
 * @module assistant/approvals/userSchemas
 */
import { z } from 'zod'
import { ACCESS_WILDCARD } from '@stream/assistant/tools/client/user-schemas'
import type {
  USER_ROLES, createUserArgsSchema, createUsersArgsSchema, setUserAccessArgsSchema, updateUserArgsSchema,
} from '@stream/assistant/tools/client/user-schemas'
import type { CategoryScope, SourceGrant, UserCategoryGrant } from '../../api/categoryAccessApi'

export type UserRole = (typeof USER_ROLES)[number]

export type CreateUserArgs = z.infer<typeof createUserArgsSchema>
export type CreateUsersArgs = z.infer<typeof createUsersArgsSchema>
export type UpdateUserArgs = z.infer<typeof updateUserArgsSchema>
export type UserUpdates = UpdateUserArgs['updates']
export type SetUserAccessArgs = z.infer<typeof setUserAccessArgsSchema>

// ── The stored user, as the cards and executors read it ─────────────────────

/**
 * One listed user (`GET /users`), kept to the fields the tools show and
 * fingerprint. Lenient: a malformed optional field reads as its empty value
 * rather than failing the card; `sub`, flags and dates are dropped on purpose.
 */
export const userRecordSchema = z.object({
  username: z.string().min(1),
  email: z.string().catch(''),
  given_name: z.string().catch(''),
  family_name: z.string().catch(''),
  groups: z.array(z.string()).catch([]),
  enabled: z.boolean().catch(true),
})
export type UserRecord = z.infer<typeof userRecordSchema>

/** The role a user's groups give them (`admins` wins; no group reads as `users`). */
export function roleOf(groups: readonly string[]): UserRole {
  return groups.includes('admins') ? 'admins' : 'users'
}

/** A copy of `values` in locale order (fingerprints and the card show groups in one order). */
export const sortedStrings = (values: readonly string[]) => [...values].sort((a, b) => a.localeCompare(b))

/** Key-sorted JSON of what the user tools show: equal fingerprints = the same stored user. */
export function userFingerprint(user: UserRecord): string {
  return JSON.stringify({
    email: user.email,
    enabled: user.enabled,
    family_name: user.family_name,
    given_name: user.given_name,
    groups: sortedStrings(user.groups),
    username: user.username,
  })
}

/** Key-sorted JSON of a user's grant (content only — who saved it when is not part of it). */
export function accessFingerprint(grant: UserCategoryGrant): string {
  return JSON.stringify({
    all: grant.all,
    categories: sortedStrings(grant.categories),
    sourceMode: grant.sourceGrant.mode,
    sources: sortedStrings(grant.sourceGrant.sources),
  })
}

// ── Builders (what the card shows = what is saved) ──────────────────────────

/** The stored user with the proposed updates applied (a new role replaces the role groups). */
export function updatedUserRecord(user: UserRecord, updates: UserUpdates): UserRecord {
  return {
    ...user,
    given_name: updates.given_name ?? user.given_name,
    family_name: updates.family_name ?? user.family_name,
    groups: updates.role === undefined ? user.groups : [updates.role],
    enabled: updates.enabled ?? user.enabled,
  }
}

const isWildcardOnly = (values: readonly string[]) => values.length === 1 && values[0] === ACCESS_WILDCARD

/** `sources` as the grant it saves: omitted = unchanged, null = the default rule, `['*']` = every source. */
function sourceGrantOf(sources: readonly string[] | null | undefined): SourceGrant | undefined {
  if (sources === undefined) return undefined
  if (sources === null) return { mode: 'default', sources: [] }
  return isWildcardOnly(sources) ? { mode: 'all', sources: [] } : { mode: 'list', sources: [...sources] }
}

/** What `set_user_access` saves: the category scope, and the source grant when the args name one. */
export function proposedAccess(args: SetUserAccessArgs): { grant: CategoryScope; sourceGrant: SourceGrant | undefined } {
  const grant: CategoryScope = isWildcardOnly(args.categories) ? { all: true, categories: [] } : { all: false, categories: [...args.categories] }
  return { grant, sourceGrant: sourceGrantOf(args.sources) }
}
