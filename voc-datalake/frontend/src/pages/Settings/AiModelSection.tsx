/**
 * @fileoverview Per-surface AI model selection for Settings (issue #96).
 *
 * Admins pick which allowlisted Bedrock model powers each AI *surface* (chat,
 * documents, prototypes, feedback enrichment, utilities), or leave a surface
 * on Automatic (its tuned default, or the pin when one is deployed). This is the per-surface alternative
 * to a single global model toggle: enrichment can stay on cheap Haiku while
 * the AI assistant (surface key `chat`: the floating page-aware assistant and
 * the chat page) runs on Sonnet 5.5 and prototypes on Opus 5.5. One surface,
 * `web_reviews_search` (review pages read from the Amazon Bedrock web search
 * index), picks from its own list of OpenAI GPT models (`web_search_models`,
 * its `allowlist` says so), which no other surface offers; it is listed only
 * while a deployed plugin reads with it. "Test all models" stays on the Claude
 * list (its table is about their token quotas); a GPT model is tested from its row.
 *
 * The deployment's own models (7.65.00, `custom_models`: `-c customModels`, docs/deployment.md "Bring your own
 * model") are offered on the Claude-list surfaces each declares, under "Your models"; while a row resolves to one,
 * it says so, where the model runs, its price, that the prompts are tuned for Claude, and offers its JSON and tools
 * checks (CustomModelDetails.tsx). "Test all models" stays on the Claude list.
 *
 * Draft, test, then save: changing a select only changes the row's DRAFT. The
 * row's Test button sends one request to exactly the model the draft resolves
 * to (POST /settings/model/test, no fallback), and Save writes it. Saving a
 * model whose last test was not `available` (or that was never tested) asks
 * for confirmation, but is allowed. "Test all models" runs every model in turn.
 *
 * Free-form model IDs are rejected server-side, and the PUT and the test are
 * admin-gated server-side too (not just hidden in the UI).
 *
 * Automatic is labelled by what the surface runs on it, the API's `default_id`: the resolver's precedence (a pin
 * above the surface's default, issue #275) walked through the model check (settings_handler.py `_default_of`). A pin
 * the check fails is said under each row that follows it. "Recommended" lists the model tuned for the surface, the
 * API's `built_in_default` (S4e), never the pin; unknown (an older API), the list is flat.
 *
 * Model NAMES are product names (identical in every language), so they render
 * from the server-provided `label` and are intentionally NOT in locale files —
 * the i18n gate rejects same-as-English values. Surface labels/descriptions and
 * the surrounding chrome are translated under `aiModel.*`.
 */
import { useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Cpu, Loader2, AlertCircle } from 'lucide-react'
import { api } from '../../api/client'
import ConfirmModal from '../../components/ConfirmModal/ConfirmModal'
import AiModelSurfaceRow from './AiModelSurfaceRow'
import CustomModelDetails from './CustomModelDetails'
import ImageModelRow from './ImageModelRow'
import ModelCheckStatus from './ModelCheckStatus'
import ModelTestAllPanel from './ModelTestAllPanel'
import { surfaceNotes } from './surfaceNotes'
import type { SurfaceNote } from './surfaceNotes'
import { useModelTestStatusLabel } from './modelTestStatus'
import { useModelTests } from './useModelTests'
import type { ModelTests } from './useModelTests'
import type { ModelTestStatus } from '../../api/modelTestSchema'
import { checkPollMs } from '../../api/modelSettingsSchema'
import type { ModelCheckFields, OfferedCheckField, SurfaceCheckFields, SurfaceDefaultField } from '../../api/modelSettingsSchema'
import { modelSettingsKey } from '../../api/queryKeys'

interface AiModelSectionProps {
  readonly apiEndpoint: string
  /** Card renders only for admins — the backend gates the PUT server-side too. Inside a workspace: its admins. */
  readonly isAdmin: boolean
  /**
   * Whether the model check's Check again is offered (default true): the check is the AWS account's, so its start is
   * the deployment's `admins`' only (settings_handler.py `start_model_check`), also inside a workspace.
   */
  readonly canCheckAgain?: boolean
}

type ModelSettings = Awaited<ReturnType<typeof api.getModelSettings>>

/** The notes that inform, not warn: the rest say a model the surface does not run, or calls refused. */
const QUIET_NOTES: ReadonlySet<SurfaceNote['key']> = new Set(['notConfirmed', 'notChecked'])

/** A save waiting for the admin to confirm an untested or failing model. */
interface PendingSave {
  readonly surface: string
  readonly modelId: string | null
  readonly resolvedId: string
}

export default function AiModelSection({ apiEndpoint, isAdmin, canCheckAgain = true }: AiModelSectionProps) {
  const { t } = useTranslation('settings')
  const enabled = isAdmin && apiEndpoint.length > 0
  // When the page first saw the check under way (its re-read stops one claim later); null while none runs.
  const underWaySince = useRef<number | null>(null)

  const { data, isLoading, isError } = useQuery({
    queryKey: modelSettingsKey(),
    queryFn: () => api.getModelSettings(),
    enabled,
    // While a check runs (Check again, or one a read started), re-read until it lands, for at most one claim.
    refetchInterval: (query) => {
      const check = query.state.data?.model_check
      underWaySince.current = check?.under_way === true ? (underWaySince.current ?? Date.now()) : null
      return checkPollMs(check, underWaySince.current, Date.now())
    },
  })

  if (!enabled) return null

  return (
    <div className="card">
      <div className="flex items-center gap-2 mb-1">
        <Cpu size={18} className="text-accent" />
        <h2 className="text-lg font-semibold">{t('aiModel.title')}</h2>
      </div>
      <p className="text-xs text-muted mb-4">{t('aiModel.intro')}</p>
      <AiModelSectionBody data={data} isLoading={isLoading} isError={isError} canCheckAgain={canCheckAgain} />
    </div>
  )
}

interface AiModelSectionBodyProps {
  readonly data: ModelSettings | undefined
  readonly isLoading: boolean
  readonly isError: boolean
  readonly canCheckAgain: boolean
}

function AiModelSectionBody({ data, isLoading, isError, canCheckAgain }: AiModelSectionBodyProps) {
  const { t } = useTranslation('settings')

  if (isError) {
    return (
      <div className="flex items-center gap-2 text-sm text-danger" role="alert">
        <AlertCircle size={16} /> {t('aiModel.loadFailed')}
      </div>
    )
  }
  if (isLoading || !data) {
    return (
      <div className="flex items-center gap-2 text-sm text-muted">
        <Loader2 size={16} className="animate-spin" /> {t('aiModel.loading')}
      </div>
    )
  }
  return <AiModelEditor data={data} canCheckAgain={canCheckAgain} />
}


function AiModelEditor({ data, canCheckAgain }: { readonly data: ModelSettings; readonly canCheckAgain: boolean }) {
  const { t } = useTranslation('settings')
  const statusLabel = useModelTestStatusLabel()
  const queryClient = useQueryClient()
  const tests = useModelTests()
  // Surface key -> draft select value ('' = Automatic). Absent = no draft.
  const [drafts, setDrafts] = useState<Partial<Record<string, string>>>({})
  const [pending, setPending] = useState<PendingSave | null>(null)
  // The surface saved last says "Saved" until the next pick on the page (components/SavedStatus).
  const [savedSurface, setSavedSurface] = useState<string | null>(null)

  const dropDraft = (surface: string) =>
    setDrafts((current) => Object.fromEntries(Object.entries(current).filter(([key]) => key !== surface)))

  const saveMutation = useMutation({
    mutationFn: ({ surface, modelId }: PendingSave) => api.saveModelSettings(surface, modelId),
    onSuccess: async (_result, { surface }) => {
      setSavedSurface(surface)
      await queryClient.invalidateQueries({ queryKey: modelSettingsKey() })
      dropDraft(surface)
    },
  })

  // Model id → display label (product name, served by the backend), across every list, the models the model check
  // fails too (S4a: every id the answer names has its label).
  const checkFields: ModelCheckFields = data
  const unavailableList = [...(checkFields.unavailable_models ?? []), ...(checkFields.unavailable_web_search_models ?? [])]
  const labelForId = new Map([...data.available_models, ...data.web_search_models, ...data.custom_models,
    ...unavailableList].map((model) => [model.id, model.label]))
  const unavailableById = new Map(unavailableList.map((model) => [model.id, model]))
  const offeredRows: readonly (OfferedCheckField & { readonly id: string })[] = [...data.available_models, ...data.web_search_models]
  const notConfirmed = new Set(offeredRows.filter((model) => model.not_confirmed === true).map((model) => model.id))
  const custom = new Set(data.custom_models.map((model) => model.id))
  const customById = new Map(data.custom_models.map((model) => [model.id, model]))
  const labelOf = (id: string) => labelForId.get(id) ?? id

  // 🔑 The global pick (`settings.model_id`) and, below it, the deployment's default (`deployment_default`,
  // SETTINGS#model_default) outrank every surface's built-in default (shared/model_config.py
  // `automatic_model_id`), and the API's `default_id` is already that pin walked through the model check, the model
  // the surface's calls run (#275: labelling a model a pinned deployment never invokes invited an admin to "correct"
  // it). When the check fails the pin, the answer says so (`model_id_fallback`, else `deployment_default_fallback`),
  // and every row that follows the pin says what it runs instead.
  const pinIsGlobal = typeof data.model_id === 'string' && data.model_id !== ''
  const pinFall = (pinIsGlobal ? checkFields.model_id_fallback : checkFields.deployment_default_fallback) ?? null

  const requestSave = (save: PendingSave) => {
    if (tests.results[save.resolvedId]?.status === 'available') {
      saveMutation.mutate(save)
    } else {
      setPending(save)
    }
  }

  return (
    <>
      {checkFields.model_check && <ModelCheckStatus check={checkFields.model_check} canCheckAgain={canCheckAgain} />}
      <fieldset className="space-y-3">
        <legend className="sr-only">{t('aiModel.title')}</legend>
        {data.surfaces.map((surface) => {
          // What Automatic runs for this surface: the API's `default_id`. The pin does not touch `selected`: a stored
          // per-surface choice still outranks it. The web search surface picks its own GPT models, and a pin (a Claude
          // model) never reaches it; nor does it reach a surface that keeps its own default, the product extract
          // (`own_default`, shared/model_config.py), so neither says the pin's fall.
          const ownFamily = surface.allowlist === 'web_search'
          const ownDefault = ownFamily || surface.own_default
          const automaticId = surface.default_id
          const stored = surface.selected ?? ''
          const draft = drafts[surface.key] ?? stored
          const resolvedId = draft === '' ? automaticId : draft
          const customModel = customById.get(resolvedId)
          const surfaceCheck: SurfaceCheckFields & SurfaceDefaultField = surface
          const notes = surfaceNotes({ draft, stored, resolvedId, fallback: surfaceCheck.fallback ?? null,
            automaticFall: ownDefault ? null : pinFall, defaultUsable: surfaceCheck.default_usable !== false,
            notConfirmed, custom, labelOf })
            .map((note) => ({ text: t(`aiModel.check.${note.key}`, note.values), warn: !QUIET_NOTES.has(note.key) }))
          return (
            <AiModelSurfaceRow
              key={surface.key}
              surfaceKey={surface.key}
              draft={draft}
              dirty={draft !== stored}
              automaticLabel={labelOf(automaticId)}
              resolvedLabel={labelOf(resolvedId)}
              models={ownFamily ? data.web_search_models : data.available_models}
              customModels={ownFamily ? [] : data.custom_models.filter((model) => model.surfaces.includes(surface.key))}
              details={customModel && <CustomModelDetails model={customModel} tests={tests} busy={tests.allProgress !== null} />}
              notes={notes}
              unavailablePick={unavailableById.get(draft) ?? unavailableById.get(stored)}
              recommendedId={surfaceCheck.built_in_default ?? ''}
              result={tests.results[resolvedId]}
              testing={tests.testing.has(resolvedId)}
              testDisabled={isBusy(tests, resolvedId)}
              saving={saveMutation.isPending}
              justSaved={savedSurface === surface.key}
              onDraft={(value) => { setSavedSurface(null); setDrafts((current) => ({ ...current, [surface.key]: value })) }}
              onTest={() => void tests.runTest(resolvedId)}
              onSave={() => requestSave({ surface: surface.key, modelId: draft === '' ? null : draft, resolvedId })}
              onDiscard={() => dropDraft(surface.key)}
            />
          )
        })}
      </fieldset>
      {saveMutation.isError && (
        <p className="text-xs text-danger mt-2" role="alert">{t('aiModel.saveFailed')}</p>
      )}
      {data.image_model && <ImageModelRow info={data.image_model} tests={tests} />}
      <ModelTestAllPanel models={data.available_models} tests={tests} />
      <SaveConfirm
        pending={pending}
        modelLabel={pending ? labelOf(pending.resolvedId) : ''}
        lastStatus={pending ? tests.results[pending.resolvedId]?.status : undefined}
        statusLabel={statusLabel}
        onConfirm={(save) => {
          setPending(null)
          saveMutation.mutate(save)
        }}
        onCancel={() => setPending(null)}
      />
    </>
  )
}

/** A row's Test is off while its model is being tested or "Test all" is running. */
function isBusy(tests: ModelTests, modelId: string): boolean {
  return tests.allProgress !== null || tests.testing.has(modelId)
}

interface SaveConfirmProps {
  readonly pending: PendingSave | null
  readonly modelLabel: string
  /** The model's last test status this visit; undefined = never tested. */
  readonly lastStatus: ModelTestStatus | undefined
  readonly statusLabel: ReturnType<typeof useModelTestStatusLabel>
  readonly onConfirm: (save: PendingSave) => void
  readonly onCancel: () => void
}

function SaveConfirm({ pending, modelLabel, lastStatus, statusLabel, onConfirm, onCancel }: SaveConfirmProps) {
  const { t } = useTranslation('settings')
  if (!pending) return null
  const surface = t(`aiModel.surfaces.${pending.surface}.label`)
  const message = lastStatus
    ? t('aiModel.test.confirm.failed', { model: modelLabel, surface, status: statusLabel(lastStatus) })
    : t('aiModel.test.confirm.untested', { model: modelLabel, surface })
  return (
    <ConfirmModal
      isOpen
      variant="warning"
      title={t('aiModel.test.confirm.title')}
      message={message}
      confirmLabel={t('aiModel.test.confirm.save')}
      onConfirm={() => onConfirm(pending)}
      onCancel={onCancel}
    />
  )
}
