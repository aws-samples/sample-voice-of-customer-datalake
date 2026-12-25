/**
 * @fileoverview Approval previews of the user-administration write tools.
 * Deterministic: every row is computed from the validated args and ONE fetch
 * of the stored state at render — no model-written prose.
 *
 * - create_user: a fixed table of what is created (email, role, names) and the
 *   note that Cognito emails a temporary password and nothing else is created;
 * - update_user: before → after of the changed fields against the user read
 *   fresh; the fingerprint of that user goes on the shown record, so the
 *   executor refuses if the user changed before approval;
 * - set_user_access: before → after of the categories and sources against the
 *   stored grant, fingerprinted the same way.
 *
 * @module assistant/approvals/previews/UserPreviews
 */
import { useContext, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { categoryAccessApi } from '../../../api/categoryAccessApi'
import { fetchUser, USER_ACCESS_SCOPE } from '../userExecutors'
import { ShownContext, recordAccessBase, recordUserBase } from '../shown'
import { accessFingerprint, proposedAccess, updatedUserRecord, userFingerprint } from '../userSchemas'
import { CardNote, FieldDiff, FieldTable, NothingSavedNote } from './FieldDiff'
import { accessRows, identityRows, userRows } from './userRows'
import type { FieldRow } from './FieldDiff'
import type { ShownRecord } from '../shown'
import type { CreateUserArgs, SetUserAccessArgs, UpdateUserArgs } from '../userSchemas'

export function CreateUserPreview({ args }: Readonly<{ args: CreateUserArgs }>) {
  const { t } = useTranslation('assistantTools')
  const created = { username: args.email, email: args.email, given_name: args.given_name ?? '', family_name: args.family_name ?? '', groups: [args.role], enabled: true }
  return (
    <div className="space-y-2">
      <FieldTable rows={identityRows(created, t)} label={t('preview.users.userFields')} />
      <CardNote text={t('preview.users.temporaryPasswordNote')} />
      <NothingSavedNote />
    </div>
  )
}

/**
 * The stored state a diff is computed against, read fresh under a card-local
 * key, with its fingerprint recorded on the shown record (undefined while it is
 * loading or missing, so the executor refuses rather than writes blind).
 */
function useShownBase<T>(key: readonly string[], read: () => Promise<T | undefined>, fingerprint: (value: T) => string,
  record: (shown: ShownRecord, fingerprint: string | undefined) => void) {
  const shown = useContext(ShownContext)
  const query = useQuery({ queryKey: key, queryFn: read, retry: false, staleTime: 0 })
  const { data } = query
  useEffect(() => {
    if (shown !== null) record(shown, data === undefined ? undefined : fingerprint(data))
  }, [shown, data, fingerprint, record])
  return query
}

function NotFound({ username }: Readonly<{ username: string }>) {
  const { t } = useTranslation('assistantTools')
  return <p role="alert" className="text-[12px] text-danger">{t('preview.users.notFound', { username })}</p>
}

/**
 * The before → after diff against a fresh read: a loading line while it is in
 * flight, the not-found alert when the read failed or found nothing.
 */
function BaseDiff<T>({ query, username, rows }: Readonly<{
  query: Readonly<{ data: T | undefined; isLoading: boolean; isError: boolean }>
  username: string
  rows: (base: T) => Readonly<{ before: readonly FieldRow[]; after: readonly FieldRow[] }>
}>) {
  const { t } = useTranslation('assistantTools')
  if (query.isLoading) return <p className="text-[12px] text-muted">{t('preview.loading')}</p>
  if (query.isError || query.data === undefined) return <NotFound username={username} />
  const { before, after } = rows(query.data)
  return (
    <div className="space-y-2">
      <FieldDiff beforeRows={before} afterRows={after} />
      <NothingSavedNote />
    </div>
  )
}

export function UpdateUserPreview({ args }: Readonly<{ args: UpdateUserArgs }>) {
  const { t } = useTranslation('assistantTools')
  const query = useShownBase(
    ['assistant', 'user-preview', args.username], () => fetchUser(args.username), userFingerprint, recordUserBase,
  )
  return (
    <BaseDiff query={query} username={args.username} rows={(data) => ({
      before: userRows(data, t), after: userRows(updatedUserRecord(data, args.updates), t),
    })} />
  )
}

export function UserAccessPreview({ args }: Readonly<{ args: SetUserAccessArgs }>) {
  const { t } = useTranslation('assistantTools')
  const query = useShownBase(
    ['assistant', 'user-access-preview', args.username], () => categoryAccessApi.getUserGrant(args.username, USER_ACCESS_SCOPE), accessFingerprint, recordAccessBase,
  )
  const { grant, sourceGrant } = proposedAccess(args)
  return (
    <BaseDiff query={query} username={args.username} rows={(data) => ({
      before: accessRows(data, data.sourceGrant, t), after: accessRows(grant, sourceGrant ?? data.sourceGrant, t),
    })} />
  )
}
