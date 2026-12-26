/**
 * @fileoverview One decision: verdict, rationale, measures, dates, evidence and its actions —
 * "Draft PR/FAQ" (Pursue only, then where that PR/FAQ stands) or else Edit, beside the card's ⋯ menu (Edit on a
 * Pursue, "Revisit": a new decision prefilled from this one, and Delete, asked first by the tab): two buttons a row
 * (docs/kiro-design-system.md rule 10); and, once launched, its release watch (a disclosure).
 * @module pages/ProjectDetail/decisions/DecisionCard
 */
import { Activity, FilePlus2, FileText, Loader2, Newspaper, Pencil, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useNavigate } from 'react-router-dom'
import ReviewLink from '../../../components/ReviewLink/ReviewLink'
import ReleaseWatchSection from '../../../components/ReleaseWatch/ReleaseWatchSection'
import type { Decision } from '../../../api/decisionSchema'
import type { ProjectDocument } from '../../../api/types'
import { projectDocumentPath } from '../projectPaths'
import { decisionDeepLink } from './decisionDraft'
import VerdictBadge from './VerdictBadge'
import { Tooltip } from '../../../components/Tooltip/Tooltip'
import { RowActionsMenu } from '../../../components/RowActionsMenu/RowActionsMenu'
import type { SeededJob } from './useSeededPrfaqs'

interface DecisionCardProps {
  readonly projectId: string
  readonly decision: Decision
  readonly documents: readonly ProjectDocument[]
  readonly canEdit: boolean
  readonly isPursuing: boolean
  /** The PR/FAQ job this decision seeded, once the jobs list has it. */
  readonly prfaqJob?: SeededJob
  readonly onEdit: () => void
  readonly onPursue: () => void
  readonly onDelete: () => void
}

function Measure({ label, value }: Readonly<{ label: string; value: string }>) {
  if (value === '') return null
  return (
    <div>
      <dt className="text-xs text-muted">{label}</dt>
      <dd className="text-sm whitespace-pre-wrap">{value}</dd>
    </div>
  )
}

function Evidence({ decision, documents }: Readonly<{ decision: Decision; documents: readonly ProjectDocument[] }>) {
  const { t } = useTranslation('decisions')
  if (decision.feedbackIds.length === 0 && decision.documentIds.length === 0) return null
  const titleOf = (id: string) => documents.find((d) => d.document_id === id)?.title ?? id
  return (
    <div className="text-sm space-y-1">
      <p className="text-xs text-muted">{t('evidence')}</p>
      <div className="flex flex-wrap gap-2">
        {decision.feedbackIds.map((id, index) => (
          <ReviewLink key={id} feedbackId={id} className="link">{t('releaseWatch.evidenceItem', { n: index + 1 })}</ReviewLink>
        ))}
        {decision.documentIds.map((id) => <span key={id} className="badge badge-muted">{titleOf(id)}</span>)}
      </div>
    </div>
  )
}

function PursueButton({ decision, isPursuing, onPursue }: Readonly<Pick<DecisionCardProps, 'decision' | 'isPursuing' | 'onPursue'>>) {
  const { t } = useTranslation('decisions')
  if (decision.verdict !== 'pursue') return null
  return (
    <Tooltip kind="description" content={t('actions.pursueHint')}>
      <button type="button" className="btn btn-primary btn-sm" onClick={onPursue} disabled={isPursuing}>
        {isPursuing ? <Loader2 size={14} className="animate-spin" aria-hidden /> : <Newspaper size={14} aria-hidden />}
        {decision.seededPrfaqJobId === null ? t('actions.pursue') : t('actions.pursueAgain')}
      </button>
    </Tooltip>
  )
}

/** Draft PR/FAQ (a Pursue) or Edit, and the card's ⋯ menu with the rest: two buttons a row (design system rule 10). */
function DecisionActions({ decision, revisit, isPursuing, onEdit, onPursue, onDelete }: Readonly<
  Pick<DecisionCardProps, 'decision' | 'isPursuing' | 'onEdit' | 'onPursue' | 'onDelete'> & { revisit: string }
>) {
  const { t } = useTranslation('decisions')
  const navigate = useNavigate()
  const pursue = decision.verdict === 'pursue'
  return (
    <>
      {pursue
        ? <PursueButton decision={decision} isPursuing={isPursuing} onPursue={onPursue} />
        : <button type="button" className="btn btn-secondary btn-sm" onClick={onEdit}><Pencil size={14} aria-hidden />{t('actions.edit')}</button>}
      <RowActionsMenu label={t('common:actions.moreFor', { name: decision.title })} className="p-1.5" entries={[
        ...(pursue ? [{ kind: 'action' as const, id: 'edit', label: t('actions.edit'), icon: Pencil, onSelect: onEdit }] : []),
        { kind: 'action', id: 'revisit', label: t('actions.revisit'), icon: FilePlus2, onSelect: () => { void navigate(revisit) } },
        { kind: 'separator', id: 'delete-group' },
        { kind: 'action', id: 'delete', label: t('actions.delete'), icon: Trash2, onSelect: onDelete, danger: true },
      ]} />
    </>
  )
}

/**
 * Where the PR/FAQ this decision asked for stands: requested (the job runs),
 * ready (a link that opens that document on the Documents tab) or failed. Nothing while the job is not
 * known — the "appears when the job finishes" note never outlives the job.
 */
function PrfaqStatus({ projectId, job, documents }: Readonly<{
  projectId: string; job: SeededJob | undefined; documents: readonly ProjectDocument[]
}>) {
  const { t } = useTranslation('decisions')
  if (job === undefined) return null
  if (job.status === 'failed') return <p className="text-xs text-danger">{t('actions.prfaqFailed')}</p>
  if (job.status !== 'completed') return <p className="text-xs text-muted">{t('actions.pursued')}</p>
  const documentId = job.result.document_id
  if (documentId === undefined) return null
  const title = documents.find((d) => d.document_id === documentId)?.title ?? job.result.title ?? 'PR/FAQ'
  return (
    <Link to={projectDocumentPath(projectId, documentId)} className="inline-flex items-center gap-1 text-xs link">
      <FileText size={13} aria-hidden />{t('actions.prfaqReady', { title })}
    </Link>
  )
}

function DecidedLine({ decision }: Readonly<{ decision: Decision }>) {
  const { t } = useTranslation('decisions')
  const date = decision.decidedAt.slice(0, 10)
  return (
    <p className="text-xs text-muted">
      {decision.decidedByName === '' ? t('decidedOn', { date }) : t('decidedBy', { name: decision.decidedByName, date })}
    </p>
  )
}

export default function DecisionCard({ projectId, decision, documents, canEdit, isPursuing, prfaqJob, onEdit, onPursue, onDelete }: DecisionCardProps) {
  const { t } = useTranslation('decisions')
  const [showWatch, setShowWatch] = useState(false)
  const revisit = decisionDeepLink(projectId, { title: decision.title, feedbackIds: decision.feedbackIds })
  return (
    <article className="card p-4 space-y-3" aria-label={decision.title}>
      <header className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0 space-y-1">
          <h3 className="font-semibold text-text-strong break-words">{decision.title}</h3>
          <DecidedLine decision={decision} />
        </div>
        <VerdictBadge verdict={decision.verdict} />
      </header>
      <p className="text-sm whitespace-pre-wrap">{decision.rationale}</p>
      <dl className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <Measure label={t('fields.successMetric')} value={decision.successMetric} />
        <Measure label={t('fields.killCriterion')} value={decision.killCriterion} />
        <Measure label={t('fields.reviewBy')} value={decision.reviewBy ?? ''} />
        <Measure label={t('fields.launchedAt')} value={decision.launchedAt ?? ''} />
      </dl>
      <Evidence decision={decision} documents={documents} />
      <PrfaqStatus projectId={projectId} job={prfaqJob} documents={documents} />
      <div className="flex flex-wrap gap-2">
        {canEdit && <DecisionActions decision={decision} revisit={revisit} isPursuing={isPursuing} onEdit={onEdit} onPursue={onPursue} onDelete={onDelete} />}
        {decision.launchedAt !== null && (
          <button type="button" className="btn btn-ghost btn-sm" aria-expanded={showWatch} onClick={() => setShowWatch((v) => !v)}>
            <Activity size={14} aria-hidden />{showWatch ? t('actions.hideReleaseWatch') : t('actions.releaseWatch')}
          </button>
        )}
      </div>
      {showWatch && decision.launchedAt !== null && (
        <ReleaseWatchSection query={{ launchedAt: decision.launchedAt, label: decision.title.slice(0, 120) }} />
      )}
    </article>
  )
}
