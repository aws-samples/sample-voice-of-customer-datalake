/**
 * @fileoverview The model choice's field (7.58.00): a select of the default (the caller's words: a role's default, or
 * each role's own), Auto, Opus 5.5, Sonnet 5.5, Haiku 5.5, (7.607.00) Fable 5.2 ((8.00.00) on both harnesses: on Kiro
 * the Fable model the Kiro key lists, its note saying so and that the call runs under Kiro's terms), GPT 5.6 Sol, Terra and
 * Luna (Kiro only) and "Other model…", each saying where it is available ((7.614.00) Fable greyed on a native role,
 * with why, while the account's Bedrock data retention holds it back: `refused`), a
 * note under it on what the pick means on each harness, and, only while "Other model…" is picked, the model: for a
 * role on the native harness a select of the other Bedrock models this deployment enables (no Auto there, which is
 * Kiro's alone: modelChoice.ts `choicesOn`, `otherModelsOn`), else a text field for the model id with the hint of the
 * harness it is for and what is wrong with it (modelChoice.ts `modelIssue`). For a role on Kiro, with the deployment's
 * price per Kiro credit (`creditPrice`, 7.58.00), a line saying the role is billed in Kiro credits at it, which the cost
 * cap counts.
 *
 * @module pages/Agents/ModelChoiceField
 */
import { useId } from 'react'
import clsx from 'clsx'
import { useTranslation } from 'react-i18next'
import type { TFunction } from 'i18next'
import {
  BEDROCK_MODELS, KIRO_MODELS, checkRefuses, choicesOn, draftModel, isBedrockChoice, isKiroChoice, isNamedChoice,
  modelIssue, notOffered,
  otherModelsOn,
} from './modelChoice'
import { useModelChoiceText } from './modelChoiceText'
import type { ModelDraft, ModelPick, RunHarness } from './modelChoice'

interface Props {
  readonly label: string
  /** The first option's words (the default: no choice). */
  readonly defaultLabel: string
  readonly draft: ModelDraft
  readonly onChange: (draft: ModelDraft) => void
  /** The harness the choice is for: `any` when the run's roles may be on either (not known here); (7.607.00) `mixed`
   *  when they are on both, so neither harness's own choices are offered. */
  readonly harness: RunHarness
  /** The Bedrock models this deployment enables (a native role's "Other model…" is one of them); null: not known here. */
  readonly enabled?: readonly string[] | null
  /** (7.58.00) USD per Kiro credit here (`-c engineeringKiroCreditPrice`): said for a role on Kiro; null: not said. */
  readonly creditPrice?: number | null
  /** (7.614.00) The models this deployment grants and prices but holds back for the account's Bedrock data retention
   *  (the Registry's `bedrock_refused`): on a native role Fable 5.2 among them is shown greyed, with why. */
  readonly refused?: Readonly<Record<string, string>>
  /** (7.614.00) The account's data retention mode the deployment recorded, which the held note names. */
  readonly retentionMode?: string
  readonly disabled?: boolean
  /** (7.607.00) A run's field: a named pick its harness does not offer is said to be refused (`notOffered`); the
   *  Registry's shows a saved one as it is. */
  readonly refuseUnoffered?: boolean
  /** The server's refusal of the field's save or start, in its words: said at the field, the select described by it. */
  readonly error?: string | null
  /** (8.00.00) The Fable model the Kiro key's listing names (the Registry's `kiro.fable`), which a Fable pick runs on a
   *  role on Kiro: its note names it; null: the list names none (the note says how to fix it); undefined: not known. */
  readonly kiroFable?: string | null
}

/** A Kiro role's billing line: its credits at the deployment's price, counted by the cost cap. */
function KiroCredits({ price }: Readonly<{ price: number }>) {
  const { t, i18n } = useTranslation('agents')
  const amount = new Intl.NumberFormat(i18n.language, { style: 'currency', currency: 'USD', maximumFractionDigits: 4 })
    .format(price)
  return <p className="text-[12px] text-muted">{t('modelChoice.kiroCredits', { price: amount })}</p>
}

function usePickNote(pick: ModelPick, harness: Props['harness'], kiroFable: string | null | undefined): string | null {
  const { t } = useTranslation('agents')
  const text = useModelChoiceText()
  if (pick === '') return null
  if (pick === 'other') {
    return t(harness === 'native' || harness === 'mixed' ? 'modelChoice.notes.otherNative' : 'modelChoice.notes.other')
  }
  if (pick === 'auto') return t('modelChoice.notes.auto')
  if (!isKiroChoice(pick)) return fableNote(t, harness, { model: text.choice(pick), bedrock: BEDROCK_MODELS.fable, kiroFable })
  if (!isBedrockChoice(pick)) return t('modelChoice.notes.kiroOnly', { model: text.choice(pick), kiro: KIRO_MODELS[pick] })
  return t('modelChoice.notes.named', { model: text.choice(pick), kiro: KIRO_MODELS[pick], bedrock: BEDROCK_MODELS[pick] })
}

/** (8.00.00) Fable's note on the harness the choice is for: natively Bedrock's Fable and its retention; on Kiro the Fable
 *  model the Kiro key lists (`kiroFable`), or that its list names none and how to fix it, each with Kiro's terms (the
 *  call runs outside the account's Bedrock data retention mode); on both, both. */
function fableNote(t: TFunction<'agents'>, harness: Props['harness'],
  { model, bedrock, kiroFable }: { model: string; bedrock: string; kiroFable: string | null | undefined }): string {
  if (harness === 'native') return t('modelChoice.notes.fableNative', { model, bedrock })
  if (harness === 'kiro') {
    return typeof kiroFable === 'string'
      ? t('modelChoice.notes.fableKiro', { model, kiro: kiroFable })
      : t('modelChoice.notes.fableKiroNone', { model })
  }
  return t('modelChoice.notes.fableBoth', { model, bedrock })
}

/** A native role's other model: one of the Bedrock models this deployment enables beyond the named three (a choice
 * saved earlier that is none of them is shown, said not to be enabled). */
function EnabledModel({ draft, onChange, enabled, refused = {}, disabled }: Readonly<Omit<Props, 'label' | 'defaultLabel' | 'harness' | 'creditPrice' | 'refuseUnoffered' | 'retentionMode' | 'error' | 'kiroFable'>>) {
  const { t } = useTranslation('agents')
  const id = useId()
  const models = otherModelsOn(enabled ?? [], draft.other)
  const issue = modelIssue(draft, enabled ?? [], refused)
  if (models.length === 0) return <p className="text-[12px] text-muted">{t('modelChoice.other.noneEnabled')}</p>
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-[12px] font-medium text-muted">{t('modelChoice.other.enabledLabel')}</label>
      <select id={id} className="select w-full font-mono" value={draft.other.trim()} disabled={disabled}
        aria-invalid={issue === 'notEnabled' ? true : undefined}
        aria-describedby={issue === 'notEnabled' ? `${id}-hint ${id}-issue` : `${id}-hint`}
        onChange={(event) => onChange({ pick: 'other', other: event.target.value })}>
        <option value="">{t('modelChoice.other.choose')}</option>
        {models.map((model) => <option key={model} value={model}>{model}</option>)}
      </select>
      <p id={`${id}-hint`} className="text-[12px] text-muted">{t('modelChoice.other.hint.native')}</p>
      {issue === 'notEnabled' && (
        <p id={`${id}-issue`} className="text-[12px] text-danger">{t('modelChoice.issues.notEnabled', { id: draft.other.trim() })}</p>
      )}
    </div>
  )
}

function OtherModel({ draft, onChange, harness, enabled, refused, disabled }: Readonly<Omit<Props, 'label' | 'defaultLabel' | 'creditPrice' | 'refuseUnoffered' | 'retentionMode' | 'error' | 'kiroFable'>>) {
  const { t } = useTranslation('agents')
  const id = useId()
  // (7.607.00: a run on both harnesses too: an id the native roles are not enabled for is refused at its start)
  if (harness === 'native' || harness === 'mixed') {
    return <EnabledModel draft={draft} onChange={onChange} enabled={enabled} refused={refused} disabled={disabled} />
  }
  const issue = modelIssue(draft)
  // (an id not typed yet is not marked invalid: it only holds the save or the start)
  const invalid = issue !== null && issue !== 'empty'
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-[12px] font-medium text-muted">{t('modelChoice.other.label')}</label>
      <input id={id} className="input w-full font-mono" autoComplete="off" spellCheck={false} maxLength={128} value={draft.other}
        disabled={disabled} aria-invalid={invalid ? true : undefined}
        aria-describedby={issue === null ? `${id}-hint` : `${id}-hint ${id}-issue`}
        onChange={(event) => onChange({ pick: 'other', other: event.target.value })} />
      <p id={`${id}-hint`} className="text-[12px] text-muted">{t(harness === 'kiro' ? 'modelChoice.other.hint.kiro' : 'modelChoice.other.hint.any')}</p>
      {issue !== null && (
        <p id={`${id}-issue`} className={`text-[12px] ${invalid ? 'text-danger' : 'text-muted'}`}>
          {t(`modelChoice.issues.${issue}`, { id: draft.other.trim() })}
        </p>
      )}
    </div>
  )
}

/** (7.614.00) Whether this deployment holds Fable back on a native role for the account's Bedrock data retention
 *  (`refused`, the Registry's `bedrock_refused`): then its why is said, whether Fable is greyed or the saved pick. */
function holdsFable(harness: RunHarness, held: Readonly<Record<string, string>>): boolean {
  return harness === 'native' && BEDROCK_MODELS.fable in held
}

/** (7.616.00) Whether a run's field says `pick` is not offered on its harness: never for a Fable pick while it is held,
 *  which the held note alone says why of (the start stays blocked: useRunModelOffer's blocksStart). */
function saysNotOffered(pick: ModelPick, harness: RunHarness, enabled: readonly string[] | null, holds: boolean,
  kiroFable: string | null | undefined): boolean {
  return notOffered(pick, harness, enabled, kiroFable) && !(holds && pick === 'fable')
}

/** (7.616.00) Whether a run's pick (`refuseUnoffered`) is the held Fable: kept, shown greyed, its note the field's alert;
 *  the Registry's saved pick stays a normal option. */
function heldRunPick(refuseUnoffered: boolean, holds: boolean, pick: ModelPick): boolean {
  return refuseUnoffered && holds && pick === 'fable'
}

/** (7.614.00) The named picks shown greyed, never picked: Fable while it is held and not the saved pick. */
function heldPicks(holds: boolean, picks: readonly ModelPick[]): ModelPick[] {
  return holds && !picks.includes('fable') ? ['fable'] : []
}

/** The select's options in order, each held one where it sits once enabled: before "Other model…" (else last). */
function ordered(picks: readonly ModelPick[], held: readonly ModelPick[]): { pick: ModelPick; held: boolean }[] {
  const at = picks.includes('other') ? picks.indexOf('other') : picks.length
  const open = (some: readonly ModelPick[]) => some.map((pick) => ({ pick, held: false }))
  return [...open(picks.slice(0, at)), ...held.map((pick) => ({ pick, held: true })), ...open(picks.slice(at))]
}

/** The select's description: the pick's note, the held pick's why, the model check's and the server's refusal,
 *  whichever are shown. */
function describedBy(id: string, note: string | null, holds: boolean, refusal: { check: boolean; error: boolean }):
  string | undefined {
  const parts = [...(note === null ? [] : [`${id}-note`]), ...(holds ? [`${id}-held`] : []),
    ...(refusal.check ? [`${id}-check`] : []), ...(refusal.error ? [`${id}-error`] : [])]
  return parts.length === 0 ? undefined : parts.join(' ')
}

/** The select's accessible state: invalid while the model check or the server refuses it, described by its notes. */
function selectAria(id: string, note: string | null, holds: boolean, refusal: { check: boolean; error: boolean }) {
  return { 'aria-invalid': refusal.check || refusal.error ? true : undefined,
    'aria-describedby': describedBy(id, note, holds, refusal) }
}

/** Why Fable is held, with the mode the deployment recorded (one sentence: Fable is the only one). The why shown is
 *  the locale's (`modelChoice.issues.fableRetention`): the server's value in `refused` only marks the model held. */
function HeldNote({ id, holds, mode, blocks }: Readonly<{
  id: string; holds: boolean; mode: string | undefined; blocks: boolean
}>) {
  const { t } = useTranslation('agents')
  if (!holds) return null
  // (7.616.00) the reason a run's start is held (its pick is the held Fable): said as the field's alert, alone
  return (
    <p id={`${id}-held`} role={blocks ? 'alert' : undefined} className={clsx('text-[12px]', blocks ? 'text-danger' : 'text-muted')}>
      {t('modelChoice.issues.fableRetention', { mode: mode ?? 'unknown' })}
    </p>
  )
}

/** The field's refusals, each said at the field: the model check's of the draft's model, the server's of its save or
 *  start (its alert), and a run's pick its harness does not offer. */
function RefusalNotes({ id, draft, checkFails, error, notOfferedText }: Readonly<{
  id: string; draft: ModelDraft; checkFails: boolean; error: string | null | undefined; notOfferedText: string | null
}>) {
  const { t } = useTranslation('agents')
  return (
    <>
      {checkFails && (
        <p id={`${id}-check`} className="text-[12px] text-danger">
          {t('modelChoice.issues.checkFails', { model: draftModel(draft) ?? '' })}
        </p>
      )}
      {Boolean(error) && <p id={`${id}-error`} role="alert" className="text-[12px] text-danger">{error}</p>}
      {notOfferedText !== null && <p role="alert" className="text-[12px] text-danger">{notOfferedText}</p>}
    </>
  )
}

export function ModelChoiceField({ label, defaultLabel, draft, onChange, harness, enabled = null, creditPrice = null,
  disabled = false, refuseUnoffered = false, refused: withheld = {}, retentionMode, kiroFable, error }: Props) {
  const { t } = useTranslation('agents')
  const id = useId()
  const note = usePickNote(draft.pick, harness, kiroFable)
  const picks = choicesOn(harness, draft.pick, enabled, kiroFable)
  const holds = holdsFable(harness, withheld)
  const refused = refuseUnoffered && saysNotOffered(draft.pick, harness, enabled, holds, kiroFable)
  const blocked = heldRunPick(refuseUnoffered, holds, draft.pick)
  const held = heldPicks(holds, picks)
  const checkFails = checkRefuses(draft, harness, withheld)
  const optionText = (pick: ModelPick): string => {
    if (pick === '') return defaultLabel
    return isNamedChoice(pick) ? t(`modelChoice.options.${pick}`) : t('modelChoice.options.other')
  }
  return (
    <div className="space-y-2">
      <div className="space-y-1">
        <label htmlFor={id} className="block text-[12px] font-medium text-muted">{label}</label>
        <select id={id} className="select w-full" value={draft.pick} disabled={disabled}
          {...selectAria(id, note, holds, { check: checkFails, error: Boolean(error) })}
          onChange={(event) => {
            const pick = picks.find((value) => value === event.target.value) ?? ''
            onChange({ pick, other: pick === 'other' ? draft.other : '' })
          }}>
          {ordered(picks, held).map(({ pick, held: greyed }) => (
            <option key={greyed ? `held-${pick}` : pick || 'default'} value={pick}
              disabled={greyed || (blocked && pick === 'fable')}>{optionText(pick)}</option>
          ))}
        </select>
        {note !== null && <p id={`${id}-note`} className="text-[12px] text-muted">{note}</p>}
        <HeldNote id={id} holds={holds} mode={retentionMode} blocks={blocked} />
        <RefusalNotes id={id} draft={draft} checkFails={checkFails} error={error}
          notOfferedText={refused ? t('modelChoice.issues.notOffered', { model: optionText(draft.pick) }) : null} />
      </div>
      {draft.pick === 'other' && (
        <OtherModel draft={draft} onChange={onChange} harness={harness} enabled={enabled} refused={withheld} disabled={disabled} />
      )}
      {harness === 'kiro' && creditPrice !== null && <KiroCredits price={creditPrice} />}
    </div>
  )
}
