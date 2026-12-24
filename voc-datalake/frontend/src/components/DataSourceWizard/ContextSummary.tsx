/**
 * ContextSummary component - displays summary of selected context
 */
import { useTranslation } from 'react-i18next'
import { ALL_TIME_CUSTOM_DAYS } from '../../api/baseUrl'
import type { ProjectDocument } from '../../api/types'
import type { ProjectPersona } from '../../api/projectTypes'
import type { ContextConfig } from './types'
import { useSentimentLabels, toSentimentLabels } from './sentimentLabels'
import { useDisplayLabels } from '../../hooks/useDisplayLabels'
import { useEvidenceBoards } from './featureRequestEvidence'

interface ContextSummaryProps {
  readonly config: ContextConfig
  readonly personas: ProjectPersona[]
  readonly documents: ProjectDocument[]
  /**
   * List only what is ticked, "None selected" when nothing is, never "All N": the merge wizard's, whose job reads only
   * the ticked documents, research and personas (7.622.00). The generation wizards leave it off: none ticked = all.
   */
  readonly selectedOnly?: boolean
}

/**
 * Selected item names, or the caller's already-translated fallback when nothing
 * is selected. The fallback is resolved by the caller rather than assembled here
 * so a count and its noun stay inside one translatable string — "All 3 personas"
 * cannot be built from "All" + n + "personas" in every language.
 */
function formatListOrFallback(items: string[], fallback: string): string {
  return items.length > 0 ? items.join(', ') : fallback
}

/**
 * Field label plus its separator. Takes the RESOLVED label rather than a key so
 * every `t()` call stays a literal the i18n gate can see — `label(key)` would
 * hide them all behind a dynamic argument.
 */
function withSeparator(label: string, separator: string): string {
  return `${label}${separator}`
}

// Feedback section component: sources and categories by their labels, never the stored ids (`web_trustpilot_…`).
function FeedbackSection({ config }: Readonly<{ config: ContextConfig }>) {
  const { t } = useTranslation('components')
  const sentimentLabels = useSentimentLabels()
  const labels = useDisplayLabels()
  if (!config.useFeedback) return null
  const all = t('components:dataSourceWizard.all')
  const sep = t('components:dataSourceWizard.labelSeparator')
  return (
    <div className="space-y-1">
      <p><span className="text-muted">{withSeparator(t('components:dataSourceWizard.sources'), sep)}</span> {formatListOrFallback(config.sources.map(labels.source), all)}</p>
      <p><span className="text-muted">{withSeparator(t('components:dataSourceWizard.categories'), sep)}</span> {formatListOrFallback(config.categories.map(labels.category), all)}</p>
      <p><span className="text-muted">{withSeparator(t('components:dataSourceWizard.sentiments'), sep)}</span> {
        formatListOrFallback(toSentimentLabels(config.sentiments, sentimentLabels), all)
      }</p>
      <p><span className="text-muted">{withSeparator(t('components:dataSourceWizard.timeRange'), sep)}</span> {config.days === ALL_TIME_CUSTOM_DAYS ? t('components:dataSourceWizard.allTime') : t('components:dataSourceWizard.lastDays', { days: config.days })}</p>
    </div>
  )
}

/** "Feature requests: All boards" or the picked boards' names (the ids while the listing loads). */
function FeatureRequestsLine({ config }: Readonly<{ config: ContextConfig }>) {
  const { t } = useTranslation('components')
  const { boards } = useEvidenceBoards(config.useFeatureRequests)
  if (!config.useFeatureRequests) return null
  const sep = t('components:dataSourceWizard.labelSeparator')
  const names = config.featureRequestBoardIds.map((id) => boards.find((board) => board.board_id === id)?.name ?? id)
  return (
    <p data-testid="summary-feature-requests"><span className="text-muted">{withSeparator(t('components:dataSourceWizard.featureRequests.title'), sep)}</span> {
      formatListOrFallback(names, t('components:dataSourceWizard.featureRequests.allBoards'))
    }</p>
  )
}

interface EmptyListCounts {
  readonly personas: number
  readonly documents: number
  readonly research: number
}

/**
 * Each list's text when nothing in it is ticked: "All N …" (none ticked = all, the generation wizards'), or "None
 * selected" where the summary lists only what is ticked (`selectedOnly`, the merge wizard's).
 */
function useEmptyListLabels(selectedOnly: boolean, counts: EmptyListCounts) {
  const { t } = useTranslation('components')
  if (selectedOnly) {
    const none = t('components:dataSourceWizard.noneSelected')
    return { personas: none, documents: none, research: none }
  }
  return {
    personas: t('components:dataSourceWizard.allPersonas', { count: counts.personas }),
    documents: t('components:dataSourceWizard.allDocuments', { count: counts.documents }),
    research: t('components:dataSourceWizard.allResearch', { count: counts.research }),
  }
}

export default function ContextSummary({ config, personas, documents, selectedOnly = false }: ContextSummaryProps) {
  const { t } = useTranslation('components')
  const sep = t('components:dataSourceWizard.labelSeparator')
  const selectedPersonas = personas.filter(p => config.selectedPersonaIds.includes(p.persona_id))
  const researchDocs = documents.filter(d => d.document_type === 'research')
  const otherDocs = documents.filter(d => d.document_type !== 'research')
  const selectedDocs = otherDocs.filter(d => config.selectedDocumentIds.includes(d.document_id))
  const selectedResearch = researchDocs.filter(d => config.selectedResearchIds.includes(d.document_id))
  const empty = useEmptyListLabels(selectedOnly, {
    personas: personas.length, documents: otherDocs.length, research: researchDocs.length,
  })

  const hasNoSources = !config.useFeedback && !config.usePersonas && !config.useDocuments && !config.useResearch
    && !config.useFeatureRequests

  return (
    <div className="bg-bg-accent rounded-lg p-4 space-y-2 text-sm">
      <h4 className="font-medium">{t('components:dataSourceWizard.contextSummary')}</h4>
      
      <FeedbackSection config={config} />
      
      {config.usePersonas && (
        <p><span className="text-muted">{withSeparator(t('components:dataSourceWizard.personas'), sep)}</span> {
          formatListOrFallback(selectedPersonas.map(p => p.name), empty.personas)
        }</p>
      )}
      
      {config.useDocuments && (
        <p><span className="text-muted">{withSeparator(t('components:dataSourceWizard.documents'), sep)}</span> {
          formatListOrFallback(selectedDocs.map(d => d.title), empty.documents)
        }</p>
      )}
      
      {config.useResearch && (
        <p><span className="text-muted">{withSeparator(t('components:dataSourceWizard.research'), sep)}</span> {
          formatListOrFallback(selectedResearch.map(d => d.title), empty.research)
        }</p>
      )}
      
      <FeatureRequestsLine config={config} />

      {hasNoSources && (
        <p className="text-muted italic">{t('components:dataSourceWizard.noDataSourcesSelected')}</p>
      )}
    </div>
  )
}
