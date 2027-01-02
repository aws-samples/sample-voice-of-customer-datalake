/**
 * @fileoverview "Delete all data from a source": every review of one source and
 * every raw file under its `raw/<source>/` folder, as one erasure job
 * (`POST /settings/erasure` with `field: 'source'`). Admin only; irreversible,
 * so the dialog asks for the source id to be typed.
 *
 * The picker lists what the server accepts (`GET /settings/erasure` → `sources`:
 * configured profiles plus every source with counted data). The started job's
 * progress (reviews, then raw files) comes from the shared, polled job list.
 *
 * The source keeps running: the dialog says so, and warns when the page-wide
 * `GET /sources/status` read (the one every source card shares) shows its
 * schedule on. A source with no schedule of its own (a Web Reviews page, a form)
 * gets the static text only.
 *
 * In a workspace other than default it erases that workspace's own source, for its admins, and before the move a
 * deployment admin may pick the deployment's own data instead (7.615.00: erasureScope.ts); a caller who may do
 * neither is told so, and nothing is sent. Inside default, once the deployment has moved into default, it erases
 * default's own source, sent naming default, its picker and jobs read there too (7.606.00, (e4)'s follow-up); a caller
 * who is not one of default's admins is told so, and nothing is sent.
 *
 * @module components/SourcesManager/SourceErasurePanel
 */
import { useId, useMemo, useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Trash2 } from 'lucide-react'
import { api } from '../../api/client'
import { sourcesStatusKey } from '../../api/queryKeys'
import { sourceProfilesApi, sourceProfilesKey } from '../../api/sourceProfilesApi'
import type { ErasureJob, SourceProfile } from '../../api/sourceProfilesApi'
import type { SourcesStatus } from '../../api/sourcesStatusSchema'
import type { HeaderScope } from '../../api/baseUrl'
import { sourceLabel } from '../../utils/displayLabels'
import DeleteSourceDataDialog from './DeleteSourceDataDialog'
import { ErasureJobDetails, ErasureSection, ErasureStartError, ErasureStatusBadge, ErasureWaitingNote } from './erasureParts'
import { errorReason, useErasableSources, useErasableSourcesUnread, useErasureJobs, useStartErasure } from './useErasureJobs'
import { reportOf } from './erasureServerReport'
import { readMoveAgain, scopeKeyPart, useMoveReadOnFocus, useWholeSourceScope, wholeSourceRefusal } from './erasureScope'
import { currentWorkspace, useCurrentWorkspace } from '../../workspace/currentWorkspace'
import { useIsAdmin } from '../../store/authStore'
import { DEFAULT_WORKSPACE_SLUG } from '../../workspace/workspacePath'
import { useDeploymentMoved } from '../../workspace/workspacesRequired'

type Phase = NonNullable<ErasureJob['phase']>
/** The phases with words of their own. A whole-source job never runs the members phase (only an erasure by email
 *  without a source does); it keeps its words, so a job row that ever names it still reads right. */
const PROGRESS_KEYS: Partial<Record<Phase, string>> = {
  items: 'components:sourceErasure.progress.items',
  radar: 'components:sourceErasure.progress.radar',
  boards: 'components:sourceErasure.progress.boards',
  members: 'components:sourceErasure.progress.members',
  raw: 'components:sourceErasure.progress.raw',
  lineage: 'components:sourceErasure.progress.lineage',
}
/** The worker's other phases (lambda/jobs/retention/handler.py `_phases`: the registries check, a form's test
 *  responses, the exports, the workspaces' projects and lineage, the participants, the agents' memory and the
 *  engineering lineage) read as one neutral step, never as "Deleting reviews" (7.97.00). */
const OTHER_PROGRESS_KEY = 'components:sourceErasure.progress.other'
const DONE_PROGRESS_KEY = 'components:sourceErasure.progress.done'

function progressKey(job: ErasureJob): string {
  if (job.status === 'completed' || job.status === 'failed') return DONE_PROGRESS_KEY
  return PROGRESS_KEYS[job.phase ?? 'items'] ?? OTHER_PROGRESS_KEY
}

/** Whether `GET /sources/status` shows `source`'s own schedule turned on (unknown reads as off). */
function isScheduleOn(status: SourcesStatus | undefined, source: string): boolean {
  const sources = status?.sources ?? {}
  return Object.hasOwn(sources, source) && sources[source]?.enabled === true
}

function JobProgress({ job, jobs }: Readonly<{ job: ErasureJob; jobs: readonly ErasureJob[] }>) {
  const { t } = useTranslation()
  const report = useMemo(() => reportOf(job, jobs), [job, jobs])
  return (
    <div className="flex flex-wrap items-center gap-2 text-xs text-text">
      {/* Only the progress line is live: the details' review lists (up to 200 keys each) are read on demand. */}
      <p role="status" aria-live="polite" className="flex flex-wrap items-center gap-2">
        <ErasureStatusBadge report={report} />
        <span className="font-mono text-muted">{job.source}</span>
        <span>{t(progressKey(job), {
          items: job.deleted_items, objects: job.deleted_objects,
          rows: job.phase === 'members' ? job.member_rows_deidentified : job.board_items_deidentified,
        })}</span>
        <ErasureWaitingNote job={job} />
        {job.error !== undefined && <span className="text-danger">{job.error}</span>}
      </p>
      <ErasureJobDetails job={job} report={report} />
    </div>
  )
}

export default function SourceErasurePanel({ profiles }: Readonly<{ profiles: readonly SourceProfile[] }>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourceErasure' })
  const moved = useDeploymentMoved()
  const current = useCurrentWorkspace()
  const { scope, inWorkspace, choices = [], pending, failed, retry } = useWholeSourceScope()
  const [pickedDeployment, setPickedDeployment] = useState(false)
  useMoveReadOnFocus()
  if (inWorkspace === true) {
    return (
      <WorkspaceSourceErasure profiles={profiles} name={current?.name ?? ''} choices={choices} pending={pending}
        failed={failed} retry={retry} pickedDeployment={pickedDeployment} onPick={setPickedDeployment} />
    )
  }
  if (scope === null) {
    // Once moved, only default's admins erase a whole source (there): say so, read and send nothing. When the
    // caller's workspaces could not be read, say that instead, with a way to read them again (7.610.00).
    return (
      <AccessNote failed={failed} retry={retry} failedText={t('defaultAccessFailed')}
        status={t(pending ? 'loadingDefault' : 'notDefaultsAdmin')} />
    )
  }
  return <SourceErasureForm profiles={profiles} scope={scope} note={moved ? t('inDefault') : null} />
}

/** The panel while the caller's access is not settled: a failed read, said with Try again; else what is known. */
function AccessNote({ failed, retry, failedText, status }: Readonly<{
  failed: boolean
  retry: () => void
  failedText: string
  status: string
}>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourceErasure' })
  return (
    <ErasureSection icon={Trash2} title={t('title')} description={t('description')}>
      {failed ? (
        <div role="alert" className="flex flex-wrap items-center gap-2 text-xs text-text">
          <span>{failedText}</span>
          <button type="button" onClick={retry} className="btn btn-secondary">{t('retryDefaultAccess')}</button>
        </div>
      ) : (
        <p role="status" className="text-xs text-muted">{status}</p>
      )}
    </ErasureSection>
  )
}

/**
 * The panel in a workspace other than default (7.615.00): while the caller's role there is read, said so; a failed
 * read, said so with Try again; no scope they may pick, said so (only its admins, nothing sent); else the form, with a
 * choice between the workspace's own and, before the move, the deployment's own data for a deployment admin
 * (erasureScope.ts `workspaceSourceChoices`), the workspace's first.
 */
function WorkspaceSourceErasure({
  profiles, name, choices, pending, failed, retry, pickedDeployment, onPick,
}: Readonly<{
  profiles: readonly SourceProfile[]
  name: string
  choices: readonly HeaderScope[]
  pending: boolean
  failed: boolean
  retry: () => void
  pickedDeployment: boolean
  onPick: (deployment: boolean) => void
}>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourceErasure' })
  const [first] = choices
  if (failed || pending || first === undefined) {
    return (
      <AccessNote failed={failed} retry={retry} failedText={t('workspaceAccessFailed', { name })}
        status={pending ? t('loadingWorkspace', { name }) : t('notWorkspaceAdmin', { name })} />
    )
  }
  const scope = choices.length > 1 && pickedDeployment ? 'deployment' : first
  const own = typeof scope === 'object'
  // Each choice says where it erases, in the form and its dialog (the deployment's only when it is picked).
  const note = own ? t('inWorkspace', { name }) : t('inDeploymentChoice')
  return (
    <SourceErasureForm profiles={profiles} scope={scope} note={note}
      picker={choices.length > 1 ? <ScopePicker name={name} deployment={!own} onPick={onPick} /> : null} />
  )
}

/** The choice between the workspace's own whole source and, before the move, the deployment's own data. */
function ScopePicker({ name, deployment, onPick }: Readonly<{
  name: string
  deployment: boolean
  onPick: (deployment: boolean) => void
}>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourceErasure' })
  const group = useId()
  return (
    <fieldset className="space-y-1">
      <legend className="text-xs font-medium text-text mb-1">{t('scopeLabel')}</legend>
      <label className="flex items-center gap-2 text-xs text-text">
        <input type="radio" name={group} checked={!deployment} onChange={() => onPick(false)} />
        {t('scopeWorkspace', { name })}
      </label>
      <label className="flex items-center gap-2 text-xs text-text">
        <input type="radio" name={group} checked={deployment} onChange={() => onPick(true)} />
        {t('scopeDeployment')}
      </label>
    </fieldset>
  )
}

/** The source as chosen in the scope it was chosen in (7.613.00): in another scope (the move read under the form)
 *  none is chosen, so nothing starts on a source the select no longer shows. */
function useSourceChosenIn(scope: HeaderScope): readonly [string, (chosen: string) => void] {
  const [picked, setPicked] = useState({ scope: scopeKeyPart(scope), source: '' })
  const source = picked.scope === scopeKeyPart(scope) ? picked.source : ''
  return [source, (chosen: string) => setPicked({ scope: scopeKeyPart(scope), source: chosen })]
}

/**
 * The schedules and the profiles the form reads, in the scope its erasure goes to (7.606.00's review): once moved,
 * default's (`{workspaceId}`), so the dialog warns by default's schedule and the picker names default's sources by
 * default's labels, whichever workspace the admin is in; before the move, as before (the page's profiles, and the
 * schedules read as the page reads them).
 */
function useScopedSourceReads(scope: HeaderScope, pageProfiles: readonly SourceProfile[]) {
  const named = typeof scope === 'object'
  // (the deployment's own form, picked inside a workspace before the move, warns by the deployment's schedules: an
  // unscoped read there would send the workspace's header)
  const scopedStatus = named || scope === 'deployment'
  const { data: status } = useQuery({
    queryKey: scopedStatus ? [...sourcesStatusKey(), scopeKeyPart(scope)] : sourcesStatusKey(),
    queryFn: () => (scopedStatus ? api.getSourcesStatus(undefined, scope) : api.getSourcesStatus()),
  })
  const { data: scopedProfiles = [] } = useQuery({
    queryKey: [...sourceProfilesKey(), scopeKeyPart(scope)],
    queryFn: () => sourceProfilesApi.getProfiles(scope),
    enabled: named,
  })
  return { status, profiles: named ? scopedProfiles : pageProfiles }
}

function SourceErasureForm({ profiles: pageProfiles, scope, note, picker }: Readonly<{
  profiles: readonly SourceProfile[]
  /** Where it goes: the deployment's, default by its id once moved, or the current workspace's own
   *  (erasureScope.ts). */
  scope: HeaderScope
  /** What the form and its dialog say of where it erases: default's once moved, a workspace's own (7.615.00), or
   *  nothing. */
  note: string | null
  /** The choice of scope, in a workspace other than default when there are two (7.615.00). */
  picker?: ReactNode
}>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourceErasure' })
  const selectId = useId()
  const [source, setSource] = useSourceChosenIn(scope)
  // The scope and source the confirmation was drawn for, while it is open: what the dialog said, whatever the form
  // becomes under it (a focus read can flip the move while it is open).
  const [confirming, setConfirming] = useState<{ scope: HeaderScope; source: string; note: string | null } | null>(null)
  const [startedId, setStartedId] = useState<string | null>(null)
  const { data: sources = [] } = useErasableSources(scope)
  const listRead = useErasableSourcesUnread(scope)
  const { data: jobs = [] } = useErasureJobs(scope)
  const { status, profiles } = useScopedSourceReads(scope, pageProfiles)
  const started = jobs.find((job) => job.job_id === startedId)
  const queryClient = useQueryClient()
  const deploymentAdmin = useIsAdmin()
  // The move as the server says it now (7.613.00: readMoveAgain, wholeSourceStart): a page whose scope changed since
  // its dialog was drawn sends nothing and says why, drawn again with the scope now; so does a caller who is not one
  // of default's admins.
  const start = useStartErasure(async ({ drawn, confirm, legalBasis }: {
    drawn: { scope: HeaderScope; source: string; note: string | null }; confirm: string; legalBasis: string
  }) => {
    const current = currentWorkspace()
    const refusal = wholeSourceRefusal(await readMoveAgain(queryClient), drawn.scope, current, deploymentAdmin)
    // Each refusal's own literal key, so the locale audit (ts_locale_keys) sees each reached. In a workspace other than
    // default the form drawn again is its own erasure (7.615.00), never default's.
    const ownWorkspace = current !== null && current.slug !== DEFAULT_WORKSPACE_SLUG
    if (refusal === 'scopeChanged' && ownWorkspace) {
      throw new Error(t('scopeChangedInWorkspace', { name: current.name }))
    }
    if (refusal === 'scopeChanged') throw new Error(t('scopeChanged'))
    if (refusal === 'notDefaultsAdmin') throw new Error(t('notDefaultsAdmin'))
    if (refusal === 'notWorkspaceAdmin') throw new Error(t('notWorkspaceAdmin', { name: current?.name ?? '' }))
    return sourceProfilesApi.startSourceErasure({ source: drawn.source, confirm, legalBasis }, drawn.scope)
  }, {
    onAccepted: (job) => {
      setConfirming(null)
      setStartedId(job?.job_id ?? null)
    },
    onRefused: () => setConfirming(null),
  })

  return (
    <ErasureSection icon={Trash2} title={t('title')} description={t('description')}>
      {picker}
      {note !== null && <p className="text-xs text-muted">{note}</p>}
      {listRead.unread && (
        // The list could not be read (7.613.00): said so, with a way to read it again, never "no sources".
        <div role="alert" className="flex flex-wrap items-center gap-2 text-xs text-text">
          <span>{t('sourcesUnread')}</span>
          <button type="button" onClick={listRead.retry} className="btn btn-secondary">{t('retrySources')}</button>
        </div>
      )}
      {!listRead.unread && sources.length === 0 && <p className="text-xs text-muted">{t('noSources')}</p>}
      {sources.length === 0 ? null : (
        <div className="flex flex-wrap items-end gap-3">
          <div>
            <label htmlFor={selectId} className="block text-xs font-medium text-text mb-1">{t('sourceLabel')}</label>
            <select id={selectId} value={source} onChange={(e) => setSource(e.target.value)} className="select">
              <option value="">{t('chooseSource')}</option>
              {sources.map((id) => <option key={id} value={id}>{sourceLabel(id, profiles)}</option>)}
            </select>
          </div>
          <button type="button" onClick={() => setConfirming({ scope, source, note })}
            disabled={source === '' || start.isPending}
            className="btn btn-danger">
            <Trash2 size={14} aria-hidden="true" /> {t('start')}
          </button>
        </div>
      )}
      {start.isError && <ErasureStartError text={t('startError', { reason: errorReason(start.error) })} />}
      {started !== undefined && <JobProgress job={started} jobs={jobs} />}
      {confirming !== null && (
        <DeleteSourceDataDialog source={confirming.source} scheduleOn={isScheduleOn(status, confirming.source)}
          scopeNote={confirming.note} isPending={start.isPending} onCancel={() => setConfirming(null)}
          onConfirm={(typed, legalBasis) => start.mutate({ drawn: confirming, confirm: typed, legalBasis })} />
      )}
    </ErasureSection>
  )
}
