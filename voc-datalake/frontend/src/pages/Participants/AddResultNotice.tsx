/**
 * @fileoverview What adding people to a list did: how many were added, already there or
 * newly created (an administrator's answer), or how many are on the list now (anyone
 * else's: the email probes), and each address refused with its reason.
 * @module pages/Participants/AddResultNotice
 */
import { useTranslation } from 'react-i18next'
import type { AddMembersResult } from '../../api/participantsSchema'
import { rejectReason } from './rejectReason'

export default function AddResultNotice({ result }: Readonly<{ result: AddMembersResult }>) {
  const { t } = useTranslation('participants')
  const outcome = 'accepted' in result
    ? t('lists.addAccepted', { accepted: result.accepted })
    : t('lists.addResult', { added: result.added, already: result.already, created: result.created })
  return (
    <div role="status" className="rounded-md border border-border bg-bg-accent p-2 text-xs text-text space-y-1">
      <p>{outcome}</p>
      {result.rejected.length === 0 ? null : (
        <ul className="space-y-0.5 text-danger">
          {result.rejected.map((entry) => (
            <li key={entry.email} className="break-all">{entry.email}: {rejectReason(entry.reason, t)}</li>
          ))}
        </ul>
      )}
    </div>
  )
}
