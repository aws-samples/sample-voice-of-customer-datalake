/**
 * @fileoverview Erasure: delete every review (and its raw archive) that names
 * one person — by author, source id, CSV row id or email — optionally within
 * one source. Admin only; irreversible, so it asks first.
 *
 * The value is sent once and cleared from the form when the job is accepted;
 * the job list shows only what the server keeps (a hash of the value, the legal
 * basis, counts, and any uploaded file that was kept because it holds other rows).
 * The list polls while a job is queued or running, and a live job shows above the form ("An erasure is running",
 * 8.00.00 FX5: RunningErasureNote.tsx), as does a start the server refused because one runs (its 409 names it).
 *
 * Once the deployment has moved into default, an erasure by email is the deployment's, which reaches every workspace,
 * and its jobs show in a list of their own beside the current workspace's; the other fields still name the current
 * workspace (7.606.00, (e4)'s follow-up: erasureScope.ts).
 *
 * "Within source" offers the profiles and every source the panel's scope lists (`GET /settings/erasure` →
 * `person_sources`, the same list its jobs come from: the scope's profiles and the sources with counted data, in every
 * workspace), so a source with no profile can still be chosen for an erasure by source id or CSV row id (7.613.00:
 * default has no profile once moved, and a workspace's sources need none).
 *
 * @module components/SourcesManager/ErasurePanel
 */
import { useId, useMemo, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Eraser } from 'lucide-react'
import ConfirmModal from '../ConfirmModal/ConfirmModal'
import { ERASURE_FIELDS, sourceProfilesApi } from '../../api/sourceProfilesApi'
import { isLegalBasis } from '../../utils/legalBasis'
import LegalBasisField from '../LegalBasisField/LegalBasisField'
import type { ErasureField, ErasureJob, ErasureJobField, SourceProfile } from '../../api/sourceProfilesApi'
import type { HeaderScope, RequestScope } from '../../api/baseUrl'
import { sourceLabel } from '../../utils/displayLabels'
import {
  ErasureJobDetails, ErasureSection, ErasureStatusBadge, ErasureWaitingNote, ErasureWorkspaceItems,
} from './erasureParts'
import {
  useErasureJobs, useErasureNextCursor, useOlderErasureJobs, usePersonErasureSources, useStartErasure,
} from './useErasureJobs'
import { reportOf } from './erasureServerReport'
import { useCurrentWorkspace } from '../../workspace/currentWorkspace'
import { useDeploymentMoved } from '../../workspace/workspacesRequired'
import { personErasureScope, readMoveAgain, useMoveReadOnFocus } from './erasureScope'
import { Tooltip } from '../Tooltip/Tooltip'
import AgentMemoryLift from './AgentMemoryLift'
import { ErasureStartRefusal, RunningErasureBanner } from './RunningErasureNote'

const FIELD_COPY: Record<ErasureJobField, { labelKey: string }> = {
  author: { labelKey: 'components:erasure.fields.author' },
  source_id: { labelKey: 'components:erasure.fields.source_id' },
  csv_row_id: { labelKey: 'components:erasure.fields.csv_row_id' },
  email: { labelKey: 'components:erasure.fields.email' },
  ballot_id: { labelKey: 'components:erasure.fields.ballot_id' },
  source: { labelKey: 'components:erasure.fields.source' },
}

/** An item id / CSV row id is unique only within a source, so the API requires `source` for these. */
const SOURCE_SCOPED_FIELDS: ReadonlySet<ErasureField> = new Set<ErasureField>(['source_id', 'csv_row_id'])
/** A room vote's ballot id (8.00.00) names no source: the API refuses one, so none is offered or sent. */
const SOURCELESS_FIELDS: ReadonlySet<ErasureField> = new Set<ErasureField>(['ballot_id'])

function isErasureField(value: string): value is ErasureField {
  return ERASURE_FIELDS.some((f) => f === value)
}

/** One job of the list; `jobs` (the whole list, one scope's) lets a later job resolve what this one left. */
function JobRow({ job, jobs }: Readonly<{ job: ErasureJob; jobs: readonly ErasureJob[] }>) {
  const { t } = useTranslation('components', { keyPrefix: 'erasure' })
  const { t: tAll } = useTranslation()
  // The row's follow-ups, what a later job resolved and its badge: the API's (8.00.00), else computed once (q2-11).
  const report = useMemo(() => reportOf(job, jobs), [job, jobs])
  return (
    <li className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs py-2 border-t border-border first:border-t-0">
      <ErasureStatusBadge report={report} />
      <span className="text-text">{tAll(FIELD_COPY[job.field].labelKey)}</span>
      {job.source !== undefined && <span className="font-mono text-muted">{job.source}</span>}
      <Tooltip kind="description" content={job.value_hash}>
        <span className="font-mono text-muted">{job.value_hash.slice(0, 12)}</span>
      </Tooltip>
      <span className="text-text">{t('counts', { items: job.deleted_items, objects: job.deleted_objects })}</span>
      <ErasureWorkspaceItems job={job} />
      <ErasureWaitingNote job={job} />
      <span className="text-muted">{job.started_by} · {job.created_at}</span>
      {job.error !== undefined && <span className="text-danger">{job.error}</span>}
      <ErasureJobDetails job={job} report={report} />
    </li>
  )
}

/**
 * Where the erasure reaches, as a note's key, or null for none. Inside a workspace the request names it
 * (`X-Workspace-Id`), and the server erases that workspace's reviews only, by any field, an email included
 * (lambda/shared/erasure_scope.py). Outside one, only an email is one person everywhere: an erasure by email also
 * reaches every workspace (lambda/shared/retention.py `reaches_workspaces`); the other fields, the deployment's own
 * reviews only.
 */
function useReachNote(field: ErasureField, scope?: RequestScope): string | null {
  const { t } = useTranslation('components', { keyPrefix: 'erasure' })
  const inWorkspace = useCurrentWorkspace() !== null
  const moved = useDeploymentMoved()
  // The scope it is sent in: the one given (a dialog's, as drawn), else the page's now (personErasureScope). Once
  // moved, an email goes without the workspace: the deployment's, every workspace.
  const sent = scope ?? personErasureScope(field, moved)
  if (sent === 'deployment') return t('emailReachesWorkspaces')
  if (inWorkspace) return t('reachesThisWorkspace')
  return field === 'email' ? t('emailReachesWorkspaces') : null
}

/** The jobs past a list's newest page (8.00.00, `GET /settings/erasure?cursor=`), read a page at a time on asking. */
function OlderJobs({ scope, first }: Readonly<{ scope: HeaderScope; first: string | null }>) {
  const { t } = useTranslation('components', { keyPrefix: 'erasure' })
  const older = useOlderErasureJobs(scope, first)
  return (
    <>
      {older.jobs.length > 0 && <ul>{older.jobs.map((job) => <JobRow key={job.job_id} job={job} jobs={older.jobs} />)}</ul>}
      {older.next !== null && (
        <button type="button" className="btn btn-secondary btn-sm mt-2" disabled={older.isPending} onClick={older.load}>
          {older.isPending ? t('olderLoading') : t('showOlder')}
        </button>
      )}
      {older.isError && <p role="alert" className="text-xs text-danger mt-1">{t('olderFailed')}</p>}
    </>
  )
}

/** One scope's jobs, under its title; each with the API's report (else resolved within its own list, `jobReport`'s
 *  `jobs`), then the older ones on asking. */
function JobList({ title, jobs, scope, enabled = true }: Readonly<{
  title: string; jobs: readonly ErasureJob[]; scope: HeaderScope; enabled?: boolean
}>) {
  const { t } = useTranslation('components', { keyPrefix: 'erasure' })
  const { data: next = null } = useErasureNextCursor(scope, enabled)
  return (
    <div>
      <h4 className="text-xs font-medium text-text mb-1">{title}</h4>
      {jobs.length === 0 ? <p className="text-xs text-muted">{t('noJobs')}</p> : (
        <ul>{jobs.map((job) => <JobRow key={job.job_id} job={job} jobs={jobs} />)}</ul>
      )}
      <OlderJobs scope={scope} first={next} />
    </div>
  )
}

/** The "Match on" picker, with the note on where the erasure reaches. */
function MatchOnField({ field, onChange }: Readonly<{ field: ErasureField; onChange: (field: ErasureField) => void }>) {
  const { t } = useTranslation('components', { keyPrefix: 'erasure' })
  const { t: tAll } = useTranslation()
  const fieldId = useId()
  const reachId = useId()
  const note = useReachNote(field)
  const reaches = note !== null
  return (
    <div>
      <label htmlFor={fieldId} className="block text-xs font-medium text-text mb-1">{t('fieldLabel')}</label>
      <select id={fieldId} value={field} onChange={(e) => { if (isErasureField(e.target.value)) onChange(e.target.value) }} className="select"
        aria-describedby={reaches ? reachId : undefined}>
        {ERASURE_FIELDS.map((f) => <option key={f} value={f}>{tAll(FIELD_COPY[f].labelKey)}</option>)}
      </select>
      {note !== null && <p id={reachId} className="text-xs text-muted mt-1">{note}</p>}
    </div>
  )
}

/** The sources "Within source" offers: the profiles, in their order, then each source the panel's scope lists that
 *  no profile names. The list is read with the panel's jobs (one query: `useErasureJobs`), in the scope a source-scoped
 *  field is sent in (`personErasureScope`: the current workspace's). */
function useWithinSources(profiles: readonly SourceProfile[]): string[] {
  const { data: listed = [] } = usePersonErasureSources()
  return useMemo(() => {
    const profiled = profiles.map((profile) => profile.id)
    return [...profiled, ...listed.filter((id) => !profiled.includes(id))]
  }, [profiles, listed])
}

/** "Within source": the sources offered, the one chosen and its setter. The chosen one is the one last picked only
 *  while the list still names it (7.614.00): read again (its data gone, its profile removed), it is none, as the select
 *  then shows "All sources", so the form never sends a source it does not show. */
function useWithinSource(profiles: readonly SourceProfile[]): { sources: string[]; source: string; pick: (id: string) => void } {
  const [picked, pick] = useState('')
  const sources = useWithinSources(profiles)
  return { sources, source: sources.includes(picked) ? picked : '', pick }
}

/** What an open confirmation was drawn for: its scope and its source. */
interface Drawn { readonly scope: RequestScope; readonly source: string }

/** The confirm dialog's text: what is erased, and where it reaches (`useReachNote`). */
function useConfirmMessage(field: ErasureField, source: string, drawn: Drawn | null): string {
  const { t } = useTranslation('components', { keyPrefix: 'erasure' })
  const { t: tAll } = useTranslation()
  // An open dialog says the reach and the source it was drawn for (7.613.00's review; its source 7.614.00), never
  // ones redrawn from the live move or the list read again.
  const note = useReachNote(field, drawn?.scope)
  const within = drawn?.source ?? source
  const message = t('confirmMessage', { field: tAll(FIELD_COPY[field].labelKey), source: within === '' ? t('allSources') : within })
  return note === null ? message : `${message} ${note}`
}

export default function ErasurePanel({ profiles }: Readonly<{ profiles: readonly SourceProfile[] }>) {
  const { t } = useTranslation('components', { keyPrefix: 'erasure' })
  const valueId = useId()
  const sourceId = useId()
  const [field, setField] = useState<ErasureField>('author')
  const [value, setValue] = useState('')
  const [legalBasis, setLegalBasis] = useState('')
  // The scope and the source the confirmation was drawn for, while it is open (7.613.00; its source 7.614.00): what the
  // dialog said, whatever the page's state becomes under it (a focus read can flip the move, a list read drop the
  // source, while it is open).
  const [confirming, setConfirming] = useState<Drawn | null>(null)
  const moved = useDeploymentMoved()
  const queryClient = useQueryClient()
  useMoveReadOnFocus()
  const { data: jobs = [] } = useErasureJobs()
  // Once moved, the deployment-wide erasures by email are the deployment's jobs: read only then.
  const { data: deploymentJobs = [] } = useErasureJobs('deployment', moved)
  const { sources, source, pick } = useWithinSource(profiles)
  const sourceless = SOURCELESS_FIELDS.has(field)
  const needsSource = SOURCE_SCOPED_FIELDS.has(field) && source === ''
  const hintId = useId()
  const confirmMessage = useConfirmMessage(field, source, confirming)
  // The scope from the move as the server says it now, never as this page was loaded (7.613.00: readMoveAgain). If it
  // differs from the scope the confirmation was drawn for (`drawn`, recorded when it opened), nothing is sent: an
  // erasure never reaches further than it said; the page is drawn again with the reach now.
  const start = useStartErasure(async (drawn: Drawn) => {
    if (personErasureScope(field, (await readMoveAgain(queryClient)).moved) !== drawn.scope) throw new Error(t('scopeChanged'))
    return sourceProfilesApi.startErasure(
      { field, value: value.trim(), source: sourceless ? '' : drawn.source, legal_basis: legalBasis.trim() }, drawn.scope)
  }, {
    onAccepted: () => {
      setValue('')
      setLegalBasis('')
      setConfirming(null)
    },
    onRefused: () => setConfirming(null),
  })
  const refused = start.isError ? start.error : null

  return (
    <ErasureSection icon={Eraser} title={t('title')} description={t('description')}>
      <RunningErasureBanner jobs={jobs} refused={refused} />
      <div className="grid gap-3 sm:grid-cols-3">
        <MatchOnField field={field} onChange={setField} />
        <div>
          <label htmlFor={valueId} className="block text-xs font-medium text-text mb-1">{t('valueLabel')}</label>
          <input id={valueId} type="text" autoComplete="off" value={value} onChange={(e) => setValue(e.target.value)} className="input" />
        </div>
        <div>
          <label htmlFor={sourceId} className="block text-xs font-medium text-text mb-1">{t('sourceLabel')}</label>
          <select id={sourceId} value={sourceless ? '' : source} onChange={(e) => pick(e.target.value)} className="select"
            disabled={sourceless} aria-describedby={needsSource ? hintId : undefined}>
            <option value="">{t('allSources')}</option>
            {sources.map((id) => <option key={id} value={id}>{sourceLabel(id, profiles)}</option>)}
          </select>
          {needsSource && <p id={hintId} className="text-xs text-muted mt-1">{t('sourceRequired')}</p>}
        </div>
      </div>
      <LegalBasisField value={legalBasis} onChange={setLegalBasis} disabled={start.isPending} />
      <button type="button" onClick={() => setConfirming({ scope: personErasureScope(field, moved), source: sourceless ? '' : source })}
        disabled={value.trim() === '' || needsSource || !isLegalBasis(legalBasis) || start.isPending} className="btn btn-danger">
        <Eraser size={14} aria-hidden="true" /> {t('start')}
      </button>
      <ErasureStartRefusal error={refused} />
      <JobList title={t('jobsTitle')} jobs={jobs} scope="workspace" />
      {moved && <JobList title={t('deploymentJobsTitle')} jobs={deploymentJobs} scope="deployment" enabled={moved} />}
      <AgentMemoryLift />
      <ConfirmModal
        isOpen={confirming !== null}
        title={t('confirmTitle')}
        message={confirmMessage}
        confirmLabel={t('start')}
        variant="danger"
        isLoading={start.isPending}
        onConfirm={() => { if (confirming !== null) start.mutate(confirming) }}
        onCancel={() => setConfirming(null)}
      />
    </ErasureSection>
  )
}
