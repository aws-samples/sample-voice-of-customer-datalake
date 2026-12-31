/**
 * @fileoverview A participants read that failed, said as what it is.
 *
 * Only an administrator reads the deployment's participants (the owner's privacy fix, 12-02,
 * shared/participants_access.py): anyone else gets a 403, which this says plainly, with no retry, since
 * retrying cannot help. Any other failure is a load that failed, with a retry (LoadFailed). Never an empty list: a
 * refused read is not "no participants".
 *
 * @module pages/Participants/ParticipantsReadFailed
 */
import { Lock } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { apiErrorStatus } from '../../api/apiErrorStatus'
import LoadFailed from '../../components/LoadFailed/LoadFailed'
import Notice from '../../components/Notice/Notice'

/** What a caller who is no participants administrator sees, without asking (the same words as a refused read). */
export function ParticipantsAdminOnly() {
  const { t } = useTranslation('participants')
  return <Notice variant="banner" tone="warn" role="alert" icon={Lock} text={t('errors.adminOnly')} />
}

export default function ParticipantsReadFailed({ error, onRetry, retrying, message }: Readonly<{
  error: unknown
  onRetry: () => void
  retrying: boolean
  /** What failed to load, for any failure but a refusal. */
  message: string
}>) {
  if (apiErrorStatus(error) === 403) return <ParticipantsAdminOnly />
  return <LoadFailed onRetry={onRetry} retrying={retrying} message={message} />
}
