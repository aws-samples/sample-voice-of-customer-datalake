/**
 * @fileoverview A workspace's board (7.455.00): readable and administered, but closed to new requests and +1s until
 * a workspace's own erasure reaches its boards and the owner opens filing there (B4b, F3; the API's 400,
 * lambda/shared/feature_boards_access.py
 * `refuse_filing_in_workspace`). Shown instead of "New request" and of a "+1".
 * @module pages/FeatureRequests/FilingClosedNotice
 */
import { useTranslation } from 'react-i18next'

export default function FilingClosedNotice() {
  const { t } = useTranslation('featureRequests')
  return (
    <p role="status" className="card p-3 text-sm text-text-strong" data-testid="board-filing-closed">
      {t('boards.filingNotInWorkspace')}
    </p>
  )
}
