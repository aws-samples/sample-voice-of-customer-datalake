/**
 * @fileoverview "Fields" on the Data Explorer's processed tab: a reference table of what every stored field
 * of a feedback item means (`GET /feedback/catalogue`, docs/data-catalogue.md, TENETS.md D7): its type, its
 * meaning, the pipeline steps that set it, whether it holds personal data, what a `redact` / `summary_only`
 * source policy does to it and its allowed values. Collapsed by default; the read starts when it opens and is
 * kept for an hour (the catalogue changes only with a deployment). The meanings are the server's English text.
 *
 * A switch over `CATALOGUE_DATASETS` (Feedback · Projects · Documents · Personas · Aggregates · Settings · Jobs ·
 * Audit) picks the dataset (`?dataset=`, 8.00.00): beside the feedback item, a project's record, its documents, its
 * personas, the Gold metric rows, the settings rows, the jobs and the audit rows, in the same table. No source's policy
 * runs on those, so the policy column is left out where every field says `not_applicable`.
 * @module pages/DataExplorer/FeedbackFieldsPanel
 */
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import type { TFunction } from 'i18next'
import CollapsibleSection from '../../components/CollapsibleSection/CollapsibleSection'
import LoadFailed from '../../components/LoadFailed/LoadFailed'
import PressedChoices from '../../components/PressedChoices/PressedChoices'
import {
  CATALOGUE_DATASETS, FEEDBACK_CATALOGUE_STALE_MS, catalogueKey, getFeedbackCatalogue,
} from '../../api/feedbackCatalogueApi'
import type { CatalogueDataset } from '../../api/feedbackCatalogueApi'
import { fieldValues } from '../../api/feedbackCatalogueSchema'
import type { CatalogueField, CatalogueStep, FeedbackCatalogue } from '../../api/feedbackCatalogueSchema'
import { useConfigStore } from '../../store/configStore'
import { failedReads } from '../../utils/failedReads'
import { Tooltip } from '../../components/Tooltip/Tooltip'

type DataExplorerT = TFunction<'dataExplorer'>

/** The PII class as a reader names it (each key literal, so the i18n audit sees it); else the server's word. */
function piiLabel(t: DataExplorerT, pii: string): string {
  switch (pii) {
    case 'customer_text': return t('fields.pii.customer_text')
    case 'personal': return t('fields.pii.personal')
    case 'derived_text': return t('fields.pii.derived_text')
    case 'none': return t('fields.pii.none')
    default: return pii
  }
}

function effectLabel(t: DataExplorerT, effect: string): string {
  switch (effect) {
    case 'kept': return t('fields.effects.kept')
    case 'redacted': return t('fields.effects.redacted')
    case 'dropped': return t('fields.effects.dropped')
    case 'from_redacted': return t('fields.effects.from_redacted')
    case 'replaced': return t('fields.effects.replaced')
    default: return effect
  }
}

/** The policy word every field of a dataset no source policy runs on carries (shared/catalogue_kit.py). */
const NOT_APPLICABLE = 'not_applicable'

/** A dataset's tab label and the line under the tabs (literal keys, so the i18n audit sees each one). */
function datasetWords(t: DataExplorerT, dataset: CatalogueDataset): Readonly<{ label: string; description: string }> {
  switch (dataset) {
    case 'feedback': return { label: t('fields.datasets.feedback'), description: t('fields.description') }
    case 'projects': return { label: t('fields.datasets.projects'), description: t('fields.datasetDescriptions.projects') }
    case 'documents': return { label: t('fields.datasets.documents'), description: t('fields.datasetDescriptions.documents') }
    case 'personas': return { label: t('fields.datasets.personas'), description: t('fields.datasetDescriptions.personas') }
    case 'aggregates': return { label: t('fields.datasets.aggregates'), description: t('fields.datasetDescriptions.aggregates') }
    case 'settings': return { label: t('fields.datasets.settings'), description: t('fields.datasetDescriptions.settings') }
    case 'jobs': return { label: t('fields.datasets.jobs'), description: t('fields.datasetDescriptions.jobs') }
    case 'audit': return { label: t('fields.datasets.audit'), description: t('fields.datasetDescriptions.audit') }
  }
}

function datasetCaption(t: DataExplorerT, dataset: CatalogueDataset, table: string): string {
  switch (dataset) {
    case 'feedback': return t('fields.caption', { table })
    case 'projects': return t('fields.captions.projects', { table })
    case 'documents': return t('fields.captions.documents', { table })
    case 'personas': return t('fields.captions.personas', { table })
    case 'aggregates': return t('fields.captions.aggregates', { table })
    case 'settings': return t('fields.captions.settings', { table })
    case 'jobs': return t('fields.captions.jobs', { table })
    case 'audit': return t('fields.captions.audit', { table })
  }
}

/** Whether any field says what a source policy does to it (the feedback item's), so the column is shown. */
function hasPolicies(catalogue: FeedbackCatalogue): boolean {
  return catalogue.fields.some((field) => field.under_redact !== NOT_APPLICABLE || field.under_summary_only !== NOT_APPLICABLE)
}

function FieldRow({ field, steps, policies, t }: Readonly<{
  field: CatalogueField; steps: ReadonlyMap<string, string>; policies: boolean; t: DataExplorerT
}>) {
  const values = fieldValues(field)
  return (
    <tr className="border-t border-border align-top">
      <th scope="row" className="py-1.5 pr-3 text-left font-mono text-[12px] font-normal text-text-strong whitespace-nowrap">
        {field.name}
        {field.key && <span className="badge badge-muted ml-1">{t('fields.keyBadge')}</span>}
      </th>
      <td className="py-1.5 pr-3 font-mono text-[12px] text-muted">{field.type}</td>
      <td className="py-1.5 pr-3 text-[12px] text-text min-w-[16rem]">{field.meaning}</td>
      <td className="py-1.5 pr-3 text-[12px] text-muted">
        {field.set_by.map((step) => (
          <Tooltip key={step} kind="description" content={steps.get(step)}><span className="block">{step}</span></Tooltip>
        ))}
      </td>
      <td className="py-1.5 pr-3 text-[12px] text-muted">{piiLabel(t, field.pii)}</td>
      {policies ? (
        <td className="py-1.5 pr-3 text-[12px] text-muted whitespace-nowrap">
          <span className="block">{t('fields.redact', { effect: effectLabel(t, field.under_redact) })}</span>
          <span className="block">{t('fields.summaryOnly', { effect: effectLabel(t, field.under_summary_only) })}</span>
        </td>
      ) : null}
      <td className="py-1.5 text-[12px] text-muted">{values.length === 0 ? '—' : values.join(', ')}</td>
    </tr>
  )
}

function FieldsTable({ catalogue, dataset }: Readonly<{ catalogue: FeedbackCatalogue; dataset: CatalogueDataset }>) {
  const { t } = useTranslation('dataExplorer')
  if (catalogue.fields.length === 0) return <p className="text-sm text-muted">{t('fields.empty')}</p>
  const steps = new Map(catalogue.steps.map((step: CatalogueStep) => [step.name, step.meaning]))
  const policies = hasPolicies(catalogue)
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm" data-testid="feedback-fields-table">
        <caption className="sr-only">{datasetCaption(t, dataset, catalogue.table)}</caption>
        <thead>
          <tr className="text-left text-[12px] text-muted">
            <th scope="col" className="pb-1.5 pr-3 font-medium">{t('fields.columns.field')}</th>
            <th scope="col" className="pb-1.5 pr-3 font-medium">{t('fields.columns.type')}</th>
            <th scope="col" className="pb-1.5 pr-3 font-medium">{t('fields.columns.meaning')}</th>
            <th scope="col" className="pb-1.5 pr-3 font-medium">{t('fields.columns.setBy')}</th>
            <th scope="col" className="pb-1.5 pr-3 font-medium">{t('fields.columns.personalData')}</th>
            {policies ? <th scope="col" className="pb-1.5 pr-3 font-medium">{t('fields.columns.policies')}</th> : null}
            <th scope="col" className="pb-1.5 font-medium">{t('fields.columns.values')}</th>
          </tr>
        </thead>
        <tbody>
          {catalogue.fields.map((field) => <FieldRow key={field.name} field={field} steps={steps} policies={policies} t={t} />)}
        </tbody>
      </table>
    </div>
  )
}

function FieldsBody({ dataset }: Readonly<{ dataset: CatalogueDataset }>) {
  const { t } = useTranslation('dataExplorer')
  const { config } = useConfigStore()
  const query = useQuery({
    queryKey: catalogueKey(dataset),
    queryFn: () => getFeedbackCatalogue(dataset),
    staleTime: FEEDBACK_CATALOGUE_STALE_MS,
    enabled: !!config.apiEndpoint,
  })
  const failure = failedReads([query])
  if (failure.loadFailed) return <LoadFailed onRetry={failure.retry} retrying={failure.retrying} />
  if (query.data === undefined) return <p className="text-sm text-muted" role="status">{t('fields.loading')}</p>
  return <FieldsTable catalogue={query.data} dataset={dataset} />
}

export default function FeedbackFieldsPanel() {
  const { t } = useTranslation('dataExplorer')
  const [open, setOpen] = useState(false)
  const [dataset, setDataset] = useState<CatalogueDataset>('feedback')
  return (
    <CollapsibleSection title={t('fields.title')} open={open} onOpenChange={setOpen}>
      <div className="space-y-3">
        {/* The dataset switch: a segmented filter (tabs-track, `aria-pressed`). */}
        <PressedChoices label={t('fields.datasets.label')} choices={CATALOGUE_DATASETS} value={dataset} onChange={setDataset}
          display={(option) => datasetWords(t, option).label} className="tabs-track inline-flex" pressedClassName="tab tab-active"
          idleClassName="tab" />
        <p className="text-sm text-muted">{datasetWords(t, dataset).description}</p>
        <FieldsBody dataset={dataset} />
      </div>
    </CollapsibleSection>
  )
}
