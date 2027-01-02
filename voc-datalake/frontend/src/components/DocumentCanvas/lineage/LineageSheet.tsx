/**
 * @fileoverview "Lineage": a document traced back to the lake (TENETS.md D4, docs/project-workspace.md → Lineage), in
 * the app's side sheet beside the page. Each sentence that cites reviews (`[fb:<id>]`) is shown with the reviews it
 * cites, each traced (LineageReviewItem); a document that cites nothing in its text (a PR/FAQ or PRD generated before
 * 8.00.00, whose sentences carry no `[fb:<id>]`) lists the reviews it was written from instead. The first read traces what the route resolves within its bounds; the
 * footer's one button, "Load more", asks for the rest (`?ids=`, useSentenceLineage).
 *
 * @module components/DocumentCanvas/lineage/LineageSheet
 */
import { GitBranch } from 'lucide-react'
import { useMemo } from 'react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import LoadFailed from '../../LoadFailed/LoadFailed'
import SideSheet from '../../SideSheet/SideSheet'
import { failedReads } from '../../../utils/failedReads'
import LineageReviewItem from './LineageReviewItem'
import { lineageView, useSentenceLineage } from './useSentenceLineage'
import type { CitedSentence } from '../../../api/sentenceLineageSchema'
import type { LineageView } from './useSentenceLineage'

function Sentence({ sentence, view }: Readonly<{ sentence: CitedSentence; view: LineageView }>) {
  const { t } = useTranslation('projectDetail')
  const label = t('documents:lineage.sentence', { n: sentence.index + 1 })
  return (
    <li className="space-y-2" aria-label={label}>
      <blockquote className="border-l-2 border-accent pl-3 text-sm text-text [overflow-wrap:anywhere]">{sentence.text}</blockquote>
      <ul className="space-y-2" aria-label={t('documents:lineage.cites')}>
        {sentence.feedback_ids.map((id) => <li key={id}><LineageReviewItem review={view.reviews.get(id)} /></li>)}
      </ul>
    </li>
  )
}

/** One of the sheet's sections under its heading. */
function SheetSection({ heading, children }: Readonly<{ heading: string; children: ReactNode }>) {
  return (
    <section className="space-y-3">
      <h3 className="text-sm font-semibold text-text-strong">{heading}</h3>
      {children}
    </section>
  )
}

function Citations({ view }: Readonly<{ view: LineageView }>) {
  const { t } = useTranslation('projectDetail')
  return (
    <SheetSection heading={t('documents:lineage.sentencesHeading')}>
      <ol className="space-y-5">
        {view.first.sentences.map((sentence) => <Sentence key={sentence.index} sentence={sentence} view={view} />)}
      </ol>
      {view.first.sentences_truncated ? <p className="text-[12px] text-muted">{t('documents:lineage.sentencesTruncated')}</p> : null}
    </SheetSection>
  )
}

function Evidence({ view }: Readonly<{ view: LineageView }>) {
  const { t } = useTranslation('projectDetail')
  return (
    <SheetSection heading={t('documents:lineage.evidenceHeading')}>
      <p className="text-[12px] text-muted">{t('documents:lineage.evidenceNote', { n: view.first.evidence_count })}</p>
      <ul className="space-y-2" aria-label={t('documents:lineage.evidenceHeading')}>
        {view.ordered.map((review) => <li key={review.feedback_id}><LineageReviewItem review={review} /></li>)}
      </ul>
    </SheetSection>
  )
}

function LineageBody({ view }: Readonly<{ view: LineageView }>) {
  const { t } = useTranslation('projectDetail')
  const { first } = view
  const nothing = first.sentences.length === 0 && view.ordered.length === 0 && view.left === 0
  if (nothing) return <p className="text-sm text-muted">{t('documents:lineage.empty')}</p>
  return (
    <>
      <p className="text-[12px] text-muted">{t('documents:lineage.hint')}</p>
      {first.traced_by === 'citations' ? <Citations view={view} /> : <Evidence view={view} />}
      {view.unlisted > 0 ? <p className="text-[12px] text-muted">{t('documents:lineage.unlisted', { n: view.unlisted })}</p> : null}
    </>
  )
}

interface LineageSheetProps {
  readonly projectId: string
  readonly documentId: string
  /** The document's title (the sheet's description). */
  readonly title: string
  readonly onClose: () => void
}

type LineageQuery = ReturnType<typeof useSentenceLineage>

/** The footer while ids are left: how many (or that the last "Load more" failed) and the one button. */
function LoadMore({ query, left }: Readonly<{ query: LineageQuery; left: number }>) {
  const { t } = useTranslation('projectDetail')
  return (
    <>
      <span className="text-[12px] text-muted" role="status">
        {query.isFetchNextPageError ? t('documents:lineage.moreFailed') : t('documents:lineage.left', { n: left })}
      </span>
      <button type="button" className="btn btn-secondary btn-sm" disabled={query.isFetchingNextPage}
        onClick={() => { void query.fetchNextPage() }}>
        {query.isFetchingNextPage ? t('documents:lineage.loadingMore') : t('documents:lineage.loadMore')}
      </button>
    </>
  )
}

export default function LineageSheet({ projectId, documentId, title, onClose }: LineageSheetProps) {
  const { t } = useTranslation('projectDetail')
  const query = useSentenceLineage(projectId, documentId)
  const pages = query.data?.pages
  const view = useMemo(() => lineageView(pages ?? []), [pages])
  const failure = failedReads([query])
  const footer = view !== null && query.hasNextPage ? <LoadMore query={query} left={view.left} /> : undefined
  return (
    <SideSheet isOpen onClose={onClose} title={t('documents:lineage.title')} description={title} icon={GitBranch} footer={footer}>
      {failure.loadFailed ? <LoadFailed onRetry={failure.retry} retrying={failure.retrying} /> : null}
      {!failure.loadFailed && view === null ? <p className="text-sm text-muted" role="status">{t('documents:lineage.loading')}</p> : null}
      {view === null ? null : <LineageBody view={view} />}
    </SideSheet>
  )
}
