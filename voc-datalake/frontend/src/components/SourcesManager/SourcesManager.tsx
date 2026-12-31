/**
 * @fileoverview Settings → Sources: the data-protection policy of each source
 * (PII handling, retention, restricted visibility) and the dimension values and
 * tags every review from it carries; plus the erasure panels (one person, a whole source).
 *
 * A source with no profile is kept forever, visible to all, under the scope's default PII policy (7.122.00: the
 * "Sources without a profile" field above the profiles; while none is saved, a deployment made before 7.122.00 keeps
 * personal data and a workspace redacts). Edits stay in a local draft until Save (one PUT of the whole list and the
 * default, validated server-side).
 *
 * The retention windows (7.133.00) are the platform's retention defaults, not a profile's: the deployment's editor
 * reads them from `GET /settings/retention-windows` and shows each on its source's profile; Save writes them first
 * (`PUT /settings/retention-windows`, only when they changed), then the profiles without them. Windows that cannot be
 * loaded (before the upgrade step, while it moves them, or an answer that does not parse) leave the rest of the page
 * usable, with no retention field.
 *
 * Whose profiles (workspace/configScope.ts): Administration edits the deployment's (`'deployment'`, no
 * `X-Workspace-Id` from any address), beside the erasure panels (an erasure of a person in the current workspace
 * inside one, the deployment's outside; a whole-source erasure the current workspace's own in one other than default,
 * 7.615.00, else the deployment's, or default's once moved: erasureScope.ts); a workspace's settings
 * page edits the workspace's own (`'workspace'`), without them. Once the deployment has moved into default, Administration
 * shows {@link MovedSourcePolicies} instead: the windows with their own Save, and the erasure panels.
 *
 * @module components/SourcesManager
 */
import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import DraftSaveBar from '../DraftSaveBar/DraftSaveBar'
import { DraftLoadGate } from '../DraftSaveBar/DraftParts'
import { useDraftEditor } from '../DraftSaveBar/useDraftEditor'
import {
  MAX_SOURCE_PROFILES, newProfilePii, retentionWindowsKey, sourceProfilesApi, sourceProfilesKey, sourceSettingsKey,
  windowsOf, withWindows,
} from '../../api/sourceProfilesApi'
import { useDimensionsConfig, useSourceSettings } from '../../hooks/useDimensions'
import { scrapersApi } from '../../api/scrapersApi'
import { useInvalidateFeedbackData } from '../../api/invalidateFeedbackData'
import { getEnabledPlugins } from '../../plugins'
import AddSourceProfile from './AddSourceProfile'
import DefaultPiiField from './DefaultPiiField'
import type { LegacyDefault } from './DefaultPiiField'
import ErasurePanel from './ErasurePanel'
import RetentionWindowsEditor from './RetentionWindowsEditor'
import SourceErasurePanel from './SourceErasurePanel'
import SourceProfileEditor from './SourceProfileEditor'
import { draftProblem, knownSourceIds, newProfile, toDraft, toWire } from './sourceDraft'
import type { RetentionWindow, SourceProfile, SourceSettings, SourceSettingsWire } from '../../api/sourceProfilesApi'
import type { RequestScope } from '../../api/baseUrl'
import type { PiiPolicy } from '../../api/types'
import type { DraftProfile } from './sourceDraft'
import { scrapersKey } from '../../api/queryKeys'
import { scopedKey, useConfigScope } from '../../workspace/configScope'
import { useCurrentWorkspace } from '../../workspace/currentWorkspace'

/**
 * The page's draft: the profiles, and the scope's default policy for sources without one. `defaultPii` null: none
 * saved and none chosen here, so a save sends none and an old deployment's untouched page never saves `allow` on its
 * behalf (the stored value, absent, is kept).
 */
interface SourcesDraft {
  profiles: DraftProfile[]
  defaultPii: PiiPolicy | null
}

/**
 * The body of a save. The default goes only when the admin changed it from the one the page read (`read`, null when
 * none was saved), with that read one: a page left open while another admin saved another default gets a 409, and a
 * profile-only save never sends the default at all, so a stale page cannot put its old default back. On a scope with
 * none saved, picking the legacy policy back (Redact, then Keep as received) is the admin's choice: it is saved, and
 * audited, and the legacy hint goes. `etag` (8.00.00): the version of the row the page read, sent back as `base_etag`,
 * so a save another admin made since is a 409 instead of being replaced by this page's whole list.
 */
function settingsToWire({ profiles, defaultPii }: SourcesDraft, read: PiiPolicy | null, etag: string | undefined): SourceSettingsWire {
  const sources = toWire(profiles)
  const base = etag === undefined ? {} : { base_etag: etag }
  return defaultPii === null || defaultPii === read
    ? { sources, ...base }
    : { sources, default_pii: defaultPii, default_pii_read: read, ...base }
}

/** What the field shows: the draft's choice, else what sources without a profile get now (the scope's legacy one). */
function shownDefault(draft: SourcesDraft, stored: SourceSettings, inWorkspace: boolean): PiiPolicy {
  return draft.defaultPii ?? stored.defaultPii ?? (inWorkspace ? 'redact' : 'allow')
}

/** Whose legacy default the field explains while none is saved (null once one is). */
function legacyOf(stored: SourceSettings, inWorkspace: boolean): LegacyDefault {
  if (stored.defaultPiiSaved) return null
  return inWorkspace ? 'workspace' : 'deployment'
}

/**
 * Whether this editor edits the deployment's profiles, and so shows and saves the windows: Administration's
 * (`'deployment'`), or the `'workspace'` scope outside any workspace, which sends no `X-Workspace-Id` and so edits
 * the deployment's rows too (a deployment without workspaces). A workspace's own profiles hold no window.
 */
function useEditsWindows(scope: RequestScope): boolean {
  const workspace = useCurrentWorkspace()
  return scope === 'deployment' || workspace === null
}

/** The windows as one comparable text: by source id, the days and the basis (trimmed, none as empty). */
function windowsText(windows: readonly RetentionWindow[]): string {
  return JSON.stringify([...windows].sort((a, b) => a.id.localeCompare(b.id))
    .map((w) => [w.id, w.retention_days, (w.retention_legal_basis ?? '').trim()]))
}

/** What a save stored: the settings, and the windows when it saved the deployment's (null otherwise). */
interface SavedSources { settings: SourceSettings; windows: RetentionWindow[] | null }

/**
 * The windows a save writes: the profiles' (the page shows a window only on its source's profile), and every stored
 * window the page never showed (`shown`: the profiles it read), a source with no deployment profile, set through the
 * route or ingested only by workspaces. The PUT replaces the whole row, so leaving one out would end that source's
 * deletes unseen. A shown window whose profile was removed goes with it, as before 7.133.00.
 */
function windowsToSave(sources: readonly SourceProfile[], stored: readonly RetentionWindow[],
  shown: ReadonlySet<string>): RetentionWindow[] {
  const drafted = new Set(sources.map((profile) => profile.id))
  return [...windowsOf(sources), ...stored.filter((w) => !shown.has(w.id) && !drafted.has(w.id))]
}

/** The deployment's windows as a save sees them: the ones the platform holds now, and what it does with them. */
interface WindowsSave {
  /** The windows the platform holds (loaded, or written by an earlier save of this page), null when none are saved. */
  stored: readonly RetentionWindow[] | null
  /** The profiles the page read: a window of any other source is kept as it is ({@link windowsToSave}). */
  shown: ReadonlySet<string>
  /** Called as soon as the windows are written, before the profiles are. */
  written: (windows: RetentionWindow[]) => void
  /** The error a save shows when the windows were written and the profiles then failed, from that failure's reason. */
  profilesFailed: (reason: string) => string
}

/**
 * The deployment's save writes the windows first (`PUT /settings/retention-windows`), and only when they changed
 * (`stored`), then the profiles, which hold none since 7.133.00. With `stored` null (a workspace's profiles, or windows
 * that could not be loaded) only the profiles are saved: a profile edit never waits on the windows, which the platform
 * refuses to change while the upgrade step moves them. When the windows were written and the profiles then fail, the
 * error says the windows were saved (they are live: the retention run deletes under them), and `written` has already
 * told the page, so a retry sends only the profiles.
 */
async function saveSources(wire: SourceSettingsWire, scope: RequestScope, save: WindowsSave): Promise<SavedSources> {
  const { stored } = save
  if (stored === null) return { settings: await sourceProfilesApi.saveSourceSettings(wire, scope), windows: null }
  const next = windowsToSave(wire.sources, stored, save.shown)
  const changed = windowsText(next) !== windowsText(stored)
  const windows = changed ? await sourceProfilesApi.saveWindows(next) : [...stored]
  if (changed) save.written(windows)
  try {
    return { settings: await sourceProfilesApi.saveSourceSettings(wire, scope), windows }
  } catch (error) {
    if (!changed) throw error
    throw new Error(save.profilesFailed(error instanceof Error ? error.message : ''), { cause: error })
  }
}

function ProfilesEditor({ stored, windows, windowsUnavailable, withErasure, erasureId, onWindowsWritten }: Readonly<{
  stored: SourceSettings
  /** The windows loaded (the deployment's editor), or null when this editor saves none. */
  windows: readonly RetentionWindow[] | null
  windowsUnavailable: boolean
  withErasure: boolean
  erasureId: string | undefined
  /** Told the windows a save wrote, kept by the page over a remount (their profiles may then fail). */
  onWindowsWritten: (saved: readonly RetentionWindow[]) => void
}>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourcesManager' })
  const queryClient = useQueryClient()
  const invalidateFeedbackData = useInvalidateFeedbackData()
  const scope = useConfigScope()
  const workspace = useCurrentWorkspace()
  const inWorkspace = scope === 'workspace' && workspace !== null
  const { data: dimensionsConfig } = useDimensionsConfig(scope)
  const dimensions = dimensionsConfig?.dimensions ?? []
  const read = stored.defaultPiiSaved ? stored.defaultPii : null
  // What the platform holds: the windows loaded, then those a save wrote, even one whose profiles then failed (kept
  // here and by the page, not in the query cache, whose change would remount the editor and drop the draft).
  const held = useRef(windows)
  const windowsSave = (): WindowsSave => ({
    stored: held.current, shown: new Set(stored.sources.map((p) => p.id)),
    written: (saved) => { held.current = saved; onWindowsWritten(saved) },
    profilesFailed: (reason) => t('windowsSavedProfilesNot', { reason }),
  })
  const { draft, edit, barProps, onFieldBlur } = useDraftEditor({
    initial: (): SourcesDraft => ({ profiles: toDraft(stored.sources), defaultPii: read }),
    toWire: (next: SourcesDraft) => settingsToWire(next, read, stored.etag),
    problem: (next: SourcesDraft) => draftProblem(next.profiles),
    save: (wire: SourceSettingsWire) => saveSources(wire, scope, windowsSave()),
    onSaved: ({ settings, windows: savedWindows }) => {
      // Outside a workspace the workspace-scope reads (the form builder's notice) are the deployment's too.
      const scopes = workspace === null ? (['deployment', 'workspace'] as const) : [scope]
      for (const each of scopes) {
        queryClient.setQueryData(scopedKey(sourceSettingsKey(), each), settings)
        queryClient.setQueryData(scopedKey(sourceProfilesKey(), each), settings.sources)
      }
      if (savedWindows !== null) queryClient.setQueryData(retentionWindowsKey(), savedWindows)
      invalidateFeedbackData() // a profile change (restricted, PII policy) changes what the feedback reads return
    },
  })
  // Scraper reviews carry the scraper's name as their source (docs/source-policies.md).
  const { data: scrapersData } = useQuery({ queryKey: scrapersKey(), queryFn: scrapersApi.getScrapers })
  const scraperNames = (scrapersData?.scrapers ?? []).map((s) => s.name)
  const knownIds = knownSourceIds(getEnabledPlugins().map((m) => m.id), scraperNames)
  const profiles = draft.profiles
  const editProfiles = (next: DraftProfile[]) => edit({ ...draft, profiles: next })
  const update = (id: string, change: Partial<DraftProfile>) =>
    editProfiles(profiles.map((d) => (d.profile.id === id ? { ...d, ...change } : d)))
  // The server's rule for a profile it has not stored (`newProfilePii`): the saved default, else redact. A default
  // chosen on this page but not yet saved counts too: it is saved with the new profile by the same Save. A profile
  // takes the default of the moment it is added, and keeps it (its own policy, sent with it) if the default is
  // switched after: the admin sees each profile's policy in its own field.
  const newPii = newProfilePii({ defaultPii: draft.defaultPii ?? stored.defaultPii, defaultPiiSaved: draft.defaultPii !== null })
  return (
    <div className="space-y-4" onBlur={onFieldBlur}>
      <DefaultPiiField value={shownDefault(draft, stored, inWorkspace)} legacy={legacyOf(stored, inWorkspace)}
        onChange={(pii) => edit({ ...draft, defaultPii: pii })} />
      {windowsUnavailable && <p role="status" className="text-sm text-warn">{t('windowsLoadError')}</p>}
      {profiles.length === 0 && <p className="text-sm text-muted">{t('empty')}</p>}
      {profiles.map((d) => (
        <SourceProfileEditor
          key={d.profile.id}
          profile={d.profile}
          keepForever={d.keepForever}
          retentionText={d.retentionText}
          dimensions={dimensions}
          onChange={(profile) => update(d.profile.id, { profile })}
          onRetentionChange={(change) => update(d.profile.id, change)}
          onTagsValidityChange={(tagsValid) => update(d.profile.id, { tagsValid })}
          onRemove={() => editProfiles(profiles.filter((x) => x.profile.id !== d.profile.id))}
          windowsUnavailable={windowsUnavailable}
        />
      ))}
      <AddSourceProfile knownIds={knownIds} draft={profiles} disabled={profiles.length >= MAX_SOURCE_PROFILES}
        onAdd={(id) => editProfiles([...profiles, newProfile(id, newPii)])} />
      <DraftSaveBar {...barProps} />
      {withErasure && <ErasurePanels profiles={stored.sources} erasureId={erasureId} />}
    </div>
  )
}

/** The erasure panels as one target a page can focus (Administration → Privacy & access → Source policies → Erasure,
 *  `erasureId`). */
function ErasurePanels({ profiles, erasureId }: Readonly<{ profiles: readonly SourceProfile[]; erasureId: string | undefined }>) {
  return (
    <div id={erasureId} tabIndex={erasureId === undefined ? undefined : -1} className="space-y-4 scroll-mt-4 rounded-lg focus:outline-none">
      <ErasurePanel profiles={profiles} />
      <SourceErasurePanel profiles={profiles} />
    </div>
  )
}

/**
 * Administration's Source policies once the deployment has moved into default (the route split's Sources item, (e4)):
 * the profiles are default's then (its own settings page edits them; the section says so), so this shows the
 * platform's retention windows with a Save of their own (RetentionWindowsEditor.tsx) and the erasure panels, unchanged
 * (one person's erasure names the current workspace; a whole source's goes without one and answers the move's own
 * sentence). The panels name the sources from the deployment's profiles as read without a workspace.
 */
export function MovedSourcePolicies({ erasureId }: Readonly<{ erasureId?: string }>) {
  const { data } = useSourceSettings('deployment')
  return (
    <div className="space-y-6">
      <RetentionWindowsEditor />
      <ErasurePanels profiles={data?.sources ?? []} erasureId={erasureId} />
    </div>
  )
}

const NO_SETTINGS: SourceSettings = { sources: [], defaultPii: null, defaultPiiSaved: false, formsPii: null }

/**
 * Windows a save wrote while its profiles then failed: kept by the page, above the editor's remount, so an editor
 * remounted for the profiles read again starts from them, not from the older cached read, until the windows are read
 * again (`readAt`, the read's `dataUpdatedAt`, newer than the write).
 */
function useWrittenWindows(read: readonly RetentionWindow[] | undefined, readAt: number) {
  const [kept, setKept] = useState<{ readonly windows: readonly RetentionWindow[]; readonly at: number } | null>(null)
  const latest = kept !== null && kept.at >= readAt ? kept.windows : read
  return { latest, written: (saved: readonly RetentionWindow[]) => { setKept({ windows: saved, at: Date.now() }) } }
}

/**
 * `withErasure` (default on): the erasure panels (`POST /settings/erasure`). An erasure by author, source id, CSV
 * row or email names the current workspace inside one (that workspace's member admins; its reviews only) and is
 * the deployment's outside; a whole-source erasure is the current workspace's own in one other than default
 * (7.615.00, its admins), else the deployment's (no `X-Workspace-Id`, its administrators) or, once moved, default's
 * (erasureScope.ts). A workspace's settings page leaves them out: it edits only that workspace's profiles.
 * `erasureId`: the id of the panels' wrapper, which a page focuses when its address names them.
 */
export default function SourcesManager({ withErasure = true, erasureId }: Readonly<{ withErasure?: boolean; erasureId?: string }>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourcesManager' })
  const scope = useConfigScope()
  const { data, isLoading, isError, dataUpdatedAt } = useSourceSettings(scope)
  // The deployment's editor shows each source's window, the platform's (a workspace's profile has none).
  const deployment = useEditsWindows(scope)
  const windows = useQuery({ queryKey: retentionWindowsKey(), queryFn: sourceProfilesApi.getWindows, enabled: deployment })
  const { latest, written } = useWrittenWindows(windows.data, windows.dataUpdatedAt)
  const windowsUnavailable = deployment && windows.isError
  const loaded = deployment && !windowsUnavailable ? latest ?? [] : null
  const settings = data ?? NO_SETTINGS
  // A profile's own window is never shown: the platform's, or none while they cannot be loaded.
  const stored = deployment ? { ...settings, sources: withWindows(settings.sources, loaded ?? []) } : settings
  return (
    <DraftLoadGate isLoading={isLoading || (deployment && windows.isLoading)} isError={isError} errorText={t('loadError')}>
      {/* Remounted when the stored settings or the windows change, so the draft restarts from them. */}
      <ProfilesEditor key={`${dataUpdatedAt}:${windows.dataUpdatedAt}:${String(windowsUnavailable)}`} stored={stored}
        windows={loaded} windowsUnavailable={windowsUnavailable} withErasure={withErasure} erasureId={erasureId}
        onWindowsWritten={written} />
    </DraftLoadGate>
  )
}
