/**
 * @fileoverview One cited review in the Lineage sheet: resolved, its source, date, category and sentiment, a link that
 * opens it in the review modal (the reader may see it: the route resolved it with their category and source access),
 * and, under "Where the lake keeps it", its keys in the raw bucket (the Bronze versions, the Silver history). The route
 * answers those keys to every reader it resolves the review for, so they are shown to them alike. Unavailable (hidden
 * from the reader, erased since, or unknown: the route answers one shape for all three) reads neutrally, with no link;
 * a review not traced yet (left for "Load more") says so.
 *
 * @module components/DocumentCanvas/lineage/LineageReviewItem
 */
import { useTranslation } from 'react-i18next'
import ReviewLink from '../../ReviewLink/ReviewLink'
import ReviewSentimentBadge from '../../SentimentBadge/ReviewSentimentBadge'
import { SourceIcon } from '../../SourceIcon/SourceIcon'
import { formatDate, formatDateTime } from '../../../utils/dateUtils'
import { sourceLabel } from '../../../utils/displayLabels'
import { isResolved } from '../../../api/sentenceLineageSchema'
import type { LakeKey, LineageReview, ResolvedReview } from '../../../api/sentenceLineageSchema'

function KeyList({ keys, current, label }: Readonly<{ keys: readonly LakeKey[]; current: string | null; label: string }>) {
  const { t, i18n } = useTranslation('projectDetail')
  return (
    <ul className="space-y-1" aria-label={label}>
      {keys.map((entry) => (
        <li key={entry.key} className="text-[12px] text-muted">
          <code className="font-mono text-text [overflow-wrap:anywhere]">{entry.key}</code>
          {entry.key === current ? <span className="badge badge-muted ml-1">{t('documents:lineage.keys.current')}</span> : null}
          {entry.last_modified === null ? null : <span className="ml-1">{formatDateTime(entry.last_modified, i18n.language)}</span>}
        </li>
      ))}
    </ul>
  )
}

/** One tier's keys under its name, or `none` when it lists nothing; a note when the route listed one page only. */
function Tier({ label, keys, current, none, truncated }: Readonly<{
  label: string; keys: readonly LakeKey[]; current: string | null; none: string; truncated: boolean
}>) {
  const { t } = useTranslation('projectDetail')
  return (
    <div>
      <p className="text-[12px] font-medium text-text">{label}</p>
      {keys.length === 0 ? <p className="text-[12px] text-muted">{none}</p> : <KeyList keys={keys} current={current} label={label} />}
      {truncated ? <p className="text-[12px] text-muted">{t('documents:lineage.keys.truncated')}</p> : null}
    </div>
  )
}

function LakeKeys({ review }: Readonly<{ review: ResolvedReview }>) {
  const { t } = useTranslation('projectDetail')
  const { raw, silver } = review
  return (
    <details className="mt-2">
      <summary className="cursor-pointer text-[12px] text-muted focus-ring rounded-sm">{t('documents:lineage.keys.summary')}</summary>
      <div className="mt-2 space-y-2">
        <Tier label={t('documents:lineage.keys.bronze')} keys={raw.archived ? raw.versions : []} current={raw.current}
          none={t('documents:lineage.keys.notArchived')} truncated={raw.truncated} />
        <Tier label={t('documents:lineage.keys.silver')} keys={silver.versions} current={null}
          none={t('documents:lineage.keys.noHistory')} truncated={silver.truncated} />
      </div>
    </details>
  )
}

function Resolved({ review }: Readonly<{ review: ResolvedReview }>) {
  const { t, i18n } = useTranslation('projectDetail')
  const platform = review.source_platform ?? ''
  const date = formatDate(review.source_created_at, i18n.language, '', 'short')
  return (
    <div className="p-3 rounded-lg border border-border bg-card" data-testid="lineage-review">
      <div className="flex flex-wrap items-center gap-2 min-w-0">
        <SourceIcon platform={platform} channel={review.source_channel} size={16} className="flex-shrink-0 text-accent-text" />
        <span className="text-[12px] text-text">{sourceLabel(platform, [], undefined, review.source_channel)}</span>
        {date === '' ? null : <span className="text-[12px] text-muted">{date}</span>}
        {review.category === undefined ? null : <span className="badge badge-muted">{review.category}</span>}
        {review.sentiment_label === undefined ? null : <ReviewSentimentBadge sentiment={review.sentiment_label} size="sm" />}
      </div>
      <ReviewLink feedbackId={review.feedback_id} className="link mt-2 inline-block text-[12px]">
        {t('documents:lineage.openReview')}
      </ReviewLink>
      <LakeKeys review={review} />
    </div>
  )
}

/** One cited review: traced (resolved or unavailable), or `undefined` while it is still left to trace. */
export default function LineageReviewItem({ review }: Readonly<{ review: LineageReview | undefined }>) {
  const { t } = useTranslation('projectDetail')
  if (review === undefined) {
    return <p className="p-3 rounded-lg border border-dashed border-border text-[12px] text-muted">{t('documents:lineage.notTraced')}</p>
  }
  if (isResolved(review)) return <Resolved review={review} />
  return (
    <p className="p-3 rounded-lg border border-border text-[12px] text-muted" data-testid="lineage-unavailable">
      {t('documents:lineage.unavailable')}
    </p>
  )
}
