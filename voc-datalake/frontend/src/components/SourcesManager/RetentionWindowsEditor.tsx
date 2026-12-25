/**
 * @fileoverview The platform's retention windows with a Save of their own (the route split's Sources item, (e4)).
 * Once the deployment has moved into default its source profiles are default's (`PUT /settings/sources` is the
 * move's 409 without a workspace), while the windows stay the platform's: `PUT /settings/retention-windows`, shared
 * after the move, never with `X-Workspace-Id`. This editor writes only them, so no Save can write the windows and then
 * be refused on the profiles.
 *
 * One row per source: each deployment profile the page can read (`GET /settings/sources` without a workspace, the
 * deployment's rows as they were at the move), then each stored window of a source with none, by its id; a source with
 * neither is added by its id. The PUT replaces the whole row, so every window it read is sent again unless its source
 * was set to keep reviews forever. While the windows cannot be loaded (before the upgrade step, while it moves them, an
 * answer that does not parse) nothing can be saved.
 *
 * @module components/SourcesManager/RetentionWindowsEditor
 */
import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import DraftSaveBar from '../DraftSaveBar/DraftSaveBar'
import { DraftLoadGate } from '../DraftSaveBar/DraftParts'
import { useDraftEditor } from '../DraftSaveBar/useDraftEditor'
import {
  MAX_RETENTION_WINDOWS, defaultSourceProfile, retentionWindowsKey, sourceProfilesApi, windowsOf, withWindows,
} from '../../api/sourceProfilesApi'
import type { RetentionWindow, SourceProfile } from '../../api/sourceProfilesApi'
import { useSourceSettings } from '../../hooks/useDimensions'
import { sourceLabel } from '../../utils/displayLabels'
import AddSourceProfile from './AddSourceProfile'
import { RetentionBasis, RetentionField } from './SourceProfileEditor'
import { draftProblem, newProfile, toDraft, toWire } from './sourceDraft'
import type { DraftProfile } from './sourceDraft'

/** The rows: the profiles read, then a bare row for each window of a source with none, named as the cards name a source
 *  without a label (so a problem names it as its heading does); each with its window. */
function windowRows(profiles: readonly SourceProfile[], windows: readonly RetentionWindow[]): SourceProfile[] {
  const profiled = new Set(profiles.map((profile) => profile.id))
  const bare = windows.filter((window) => !profiled.has(window.id))
    .map((window) => defaultSourceProfile(window.id, sourceLabel(window.id)))
  return withWindows([...profiles, ...bare], windows)
}

/** What stops a Save: more windows than the platform takes (rows kept forever send none, so only the others count),
 *  then a window's days or legal basis, as on a profile. */
function windowsProblem(rows: readonly DraftProfile[]): ReturnType<typeof draftProblem> {
  const sending = rows.filter((row) => !row.keepForever)
  if (sending.length > MAX_RETENTION_WINDOWS) return { messageKey: TOO_MANY_WINDOWS, params: { max: MAX_RETENTION_WINDOWS } }
  return draftProblem(sending)
}

const TOO_MANY_WINDOWS = 'components:sourcesManager.problems.tooManyWindows'

function WindowsDraft({ profiles, windows }: Readonly<{
  profiles: readonly SourceProfile[]; windows: readonly RetentionWindow[]
}>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourcesManager' })
  const queryClient = useQueryClient()
  const rows = windowRows(profiles, windows)
  const { draft, edit, barProps, onFieldBlur } = useDraftEditor({
    initial: (): DraftProfile[] => toDraft(rows),
    toWire: (next: DraftProfile[]) => windowsOf(toWire(next)),
    problem: (next: DraftProfile[]) => windowsProblem(next),
    save: (next: RetentionWindow[]) => sourceProfilesApi.saveWindows(next),
    onSaved: (saved) => queryClient.setQueryData(retentionWindowsKey(), saved),
  })
  const update = (id: string, change: Partial<DraftProfile>) =>
    edit(draft.map((row) => (row.profile.id === id ? { ...row, ...change } : row)))
  return (
    <div className="space-y-3" onBlur={onFieldBlur}>
      {draft.length === 0 && <p className="text-sm text-muted">{t('windowsEmpty')}</p>}
      {draft.map((row) => {
        const name = sourceLabel(row.profile.id, rows)
        return (
          <section key={row.profile.id} aria-label={name} className="rounded-lg border border-border p-3 sm:p-4 space-y-2">
            <h4 className="text-sm font-semibold tracking-tight text-text-strong">{name}</h4>
            <RetentionField keepForever={row.keepForever} retentionText={row.retentionText}
              onChange={(change) => update(row.profile.id, change)}>
              <RetentionBasis profile={row.profile} onChange={(profile) => update(row.profile.id, { profile })} />
            </RetentionField>
          </section>
        )
      })}
      {/* A new row keeps reviews forever until its days are set, so adding one never passes the windows' cap. */}
      <AddSourceProfile knownIds={[]} draft={draft} disabled={false}
        copy={{ label: t('addWindowLabel'), hint: t('addWindowHint'), duplicate: t('windowDuplicate') }}
        onAdd={(id) => edit([...draft, { ...newProfile(id), profile: defaultSourceProfile(id, sourceLabel(id)) }])} />
      <DraftSaveBar {...barProps} />
    </div>
  )
}

export default function RetentionWindowsEditor() {
  const { t } = useTranslation('components', { keyPrefix: 'sourcesManager' })
  const titleId = useId()
  // The deployment's profiles name the rows; a failed read leaves only the windows' own sources.
  const settings = useSourceSettings('deployment')
  const windows = useQuery({ queryKey: retentionWindowsKey(), queryFn: sourceProfilesApi.getWindows })
  return (
    <section aria-labelledby={titleId} className="space-y-3">
      <div>
        <h3 id={titleId} className="text-sm font-semibold tracking-tight text-text-strong">{t('windowsTitle')}</h3>
        <p className="text-sm text-muted">{t('windowsIntro')}</p>
      </div>
      <DraftLoadGate isLoading={settings.isLoading || windows.isLoading} isError={windows.isError} errorText={t('windowsLoadError')}>
        {/* Remounted when the windows are read again (a save, another admin's), so the draft restarts from them, as
            SourcesManager's editor does; a refetch of the profiles, which only name the rows, keeps the draft. */}
        <WindowsDraft key={windows.dataUpdatedAt}
          profiles={settings.data?.sources ?? []} windows={windows.data ?? []} />
      </DraftLoadGate>
    </section>
  )
}
