/**
 * @fileoverview The model an engineering agent runs on (7.58.00), as a person chooses it: one choice for both harnesses,
 * mapped to each (the backend's `lambda/engineering/runtime/harness/model_choice.py`, the same table):
 *
 * - `auto`: Kiro chooses per task (`auto`); Kiro only, so on the native harness the role's default model;
 * - `opus`, `sonnet`, `haiku`: Claude Opus, Sonnet or Haiku 5.5 (Kiro's `claude-<family>-5.5`, Bedrock's
 *   `global.anthropic.claude-<family>-5-5`);
 * - (7.607.00) `fable`: Claude Fable 5.2: on the native harness `global.anthropic.claude-fable-5-2`, offered on a
 *   native role only where this deployment enables it; (8.00.00) on Kiro the Fable model the Kiro key's listing names
 *   (the Registry's `kiro.fable`, the server's `model_choice.listed_fable`), refused while it names none;
 *   `sol`, `terra`, `luna`: GPT 5.6 on Kiro only (`gpt-5.6-<name>`);
 * - any other model id ("Other model…"): typed by a person, used as it is on the harness the role runs on (a Kiro model
 *   id, or a Bedrock model or inference profile id this deployment enables); on Kiro a Claude Bedrock id by Kiro's name.
 *
 * On a role the native harness runs, a select offers no Auto (Kiro's alone: the role's default there) and its "Other
 * model…" is one of the Bedrock models this deployment enables (the Registry's `bedrock_enabled`: granted and priced)
 * beyond the three named, never an id typed (`choicesOn`, `otherModelsOn`). A card names no choice of its own.
 *
 * No choice (null or '') is the role's default: its card's model, on Kiro by Kiro's name for it
 * (`global.anthropic.claude-sonnet-5-5` → `claude-sonnet-5.5`, the backend's `kiro_pin.py` `kiro_model`; a model Kiro
 * has no name for is asked as it is, and the step stops for a person). Pure: the forms (ModelChoiceField.tsx), the
 * Registry and the run page read it.
 *
 * @module pages/Agents/modelChoice
 */

/** The named choices, in the order a select offers them. (7.607.00) `fable`: Fable 5.2, on both harnesses (8.00.00: on
 * Kiro by the name the key's listing gives); `sol`, `terra`, `luna`: GPT 5.6 through kiro-cli, on Kiro only (the
 * backend refuses each on the native harness). */
export const NAMED_MODEL_CHOICES = ['auto', 'opus', 'sonnet', 'haiku', 'fable', 'sol', 'terra', 'luna'] as const
export type NamedModelChoice = (typeof NAMED_MODEL_CHOICES)[number]
/** The harness a role runs on in a deployment (`-c engineeringHarness`). */
export type ModelHarness = 'native' | 'kiro'

/** The named choices only Kiro runs (7.607.00), and (8.00.00) the one whose Kiro model is no fixed name but the one the
 * Kiro key's listing gives (Fable: `KIRO_MODELS` has none). */
const KIRO_ONLY: ReadonlySet<NamedModelChoice> = new Set(['auto', 'sol', 'terra', 'luna'])
const LISTED_ON_KIRO: ReadonlySet<NamedModelChoice> = new Set(['fable'])
export type KiroChoice = Exclude<NamedModelChoice, 'fable'>
export type BedrockChoice = Exclude<NamedModelChoice, 'auto' | 'sol' | 'terra' | 'luna'>

/** Each named choice's fixed Kiro model id (Fable has none: on Kiro it runs the Fable model the key's listing names). */
export const KIRO_MODELS: Readonly<Record<KiroChoice, string>> = {
  auto: 'auto', opus: 'claude-opus-5.5', sonnet: 'claude-sonnet-5.5', haiku: 'claude-haiku-5.5',
  sol: 'gpt-5.6-sol', terra: 'gpt-5.6-terra', luna: 'gpt-5.6-luna',
}
/** Each named choice's Bedrock model id (Auto and the GPT choices have none: Kiro's alone). */
export const BEDROCK_MODELS: Readonly<Record<BedrockChoice, string>> = {
  opus: 'global.anthropic.claude-opus-5-5',
  sonnet: 'global.anthropic.claude-sonnet-5-5',
  haiku: 'global.anthropic.claude-haiku-5-5',
  fable: 'global.anthropic.claude-fable-5-2',
}
/** The GPT choices' names, as their models are called (product names: never translated). */
export const GPT_NAMES: Readonly<Record<string, string>> = {
  'gpt-5.6-sol': 'GPT 5.6 Sol', 'gpt-5.6-terra': 'GPT 5.6 Terra', 'gpt-5.6-luna': 'GPT 5.6 Luna',
}

/** Whether a named choice has a fixed Kiro model id (`KIRO_MODELS`): every one but Fable, whose Kiro model is listed. */
export function isKiroChoice(value: NamedModelChoice): value is KiroChoice {
  return !LISTED_ON_KIRO.has(value)
}

export function isBedrockChoice(value: NamedModelChoice): value is BedrockChoice {
  return !KIRO_ONLY.has(value)
}

/** A typed model id: a letter or digit, then letters, digits and `._:/-`, 128 characters at most. */
const MODEL_ID = /^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$/

/** Whether `value` is a model id a person may type: the shape above, and never `//` (no URL). */
export function isModelId(value: string): boolean {
  return MODEL_ID.test(value) && !value.includes('//')
}

export function isNamedChoice(value: unknown): value is NamedModelChoice {
  return typeof value === 'string' && NAMED_MODEL_CHOICES.some((name) => name === value)
}

/** What a form's select holds: the role's default (''), a named choice, or another id typed beside it. */
export type ModelPick = '' | NamedModelChoice | 'other'
export interface ModelDraft {
  readonly pick: ModelPick
  readonly other: string
}

/** The form's state for a stored choice (null or '' is the role's default). */
export function draftOf(choice: string | null): ModelDraft {
  if (choice === null || choice === '') return { pick: '', other: '' }
  return isNamedChoice(choice) ? { pick: choice, other: '' } : { pick: 'other', other: choice }
}

/** The choice a form's state says (null: the role's default); another id is trimmed. */
export function modelChoiceOf(draft: ModelDraft): string | null {
  if (draft.pick === '') return null
  return draft.pick === 'other' ? draft.other.trim() : draft.pick
}

/** The picks a select offers on a harness (`any`: the run's roles may be on either): the default, the named choices and
 * "Other model…"; on the native harness none of Kiro's own (Auto, the GPT choices), for a run on both harnesses
 * (`mixed`) not the GPT choices either (7.607.00), unless it is the pick already (saved while the role ran on the other
 * harness: shown as it is); and Fable on the native harness only where this deployment enables it (`enabled`, the
 * Registry's `bedrock_enabled`; null: not known here), (8.00.00) on Kiro always (its note says when the key's list names
 * no Fable model, which the save and the start then refuse), and on both harnesses only where it is enabled and the
 * Kiro key's listing names a Fable model (`kiroFable`, null: none; undefined: not known here). */
export function choicesOn(harness: RunHarness, current: ModelPick = '',
  enabled: readonly string[] | null = null, kiroFable?: string | null): readonly ModelPick[] {
  const other = new Set<NamedModelChoice>({ native: KIRO_ONLY, kiro: [], any: [], mixed: MIXED_REFUSED }[harness])
  const nativeHolds = enabled !== null && !enabled.includes(BEDROCK_MODELS.fable)
  if ((harness === 'native' || harness === 'mixed') && nativeHolds) other.add('fable')
  if (harness === 'mixed' && kiroFable === null) other.add('fable')
  return ['', ...NAMED_MODEL_CHOICES.filter((name) => name === current || !other.has(name)), 'other']
}

/** (7.607.00) A named pick the field does not offer on ``harness`` (made before the run's roles were read, say): a
 *  run's start refuses it, so a run's dialog blocks on it and says so. Never Auto, which the native harness runs as
 *  the role's default (`model_choice.bedrock_model`). */
export function notOffered(pick: ModelPick, harness: RunHarness, enabled: readonly string[] | null,
  kiroFable?: string | null): boolean {
  return isNamedChoice(pick) && pick !== 'auto' && !choicesOn(harness, '', enabled, kiroFable).includes(pick)
}

/** (8.00.00) Whether a Fable pick on Kiro waits on the Kiro key's listing: the role (or a run's roles) runs on Kiro and
 *  the listing names no Fable model (`kiroFable` null), so the save and the start refuse it; never when not known
 *  (undefined) or on the native harness. */
export function fableUnlisted(pick: ModelPick, harness: RunHarness, kiroFable?: string | null): boolean {
  return pick === 'fable' && (harness === 'kiro' || harness === 'mixed') && kiroFable === null
}

/** (7.607.00) An id naming Fable (a `fable` token, as the backend's `model_choice.native_only` reads one): on Kiro it
 *  runs the Fable model the key's listing names (8.00.00). */
export function namesFable(id: string): boolean {
  return /(?:^|[^a-z])fable(?:[^a-z]|$)/.test(id.toLowerCase())
}

/** (7.607.00) Where a run's roles run: `any` when not known here; `mixed` when some run natively and some on Kiro, so
 *  a run's one choice for every role is refused at the start for a GPT choice (a native role) and, (8.00.00) unless
 *  both harnesses take it, for Fable; neither is offered then. */
export type RunHarness = ModelHarness | 'any' | 'mixed'
const MIXED_REFUSED: ReadonlySet<NamedModelChoice> = new Set([...KIRO_ONLY].filter((name) => name !== 'auto'))

/** (7.607.00) The harness a run's model field is for, from the harness each launchable role runs on here (the
 *  Registry's `runs_on`): one harness when they all share it, else `mixed`; `any` when none is known. */
export function runHarness(runsOn: readonly ModelHarness[]): RunHarness {
  const harnesses = new Set(runsOn)
  if (harnesses.size === 0) return 'any'
  return harnesses.size === 1 ? [...harnesses][0] ?? 'any' : 'mixed'
}

/** What a native role's "Other model…" offers: the models this deployment enables beyond the three named ones, sorted;
 * with `current` first when it is none of them (a choice saved earlier, which `modelIssue` says is not enabled). */
export function otherModelsOn(enabled: readonly string[], current: string): string[] {
  const named = new Set<string>(Object.values(BEDROCK_MODELS))
  const others = [...new Set(enabled)].filter((id) => !named.has(id)).sort((a, b) => a.localeCompare(b))
  const id = current.trim()
  return id === '' || others.includes(id) ? others : [id, ...others]
}

/** Why a form's other id cannot be saved: none typed, off its shape, or (native) a model this deployment does not
 * enable; null when it can, or when the pick is not "Other model…". */
export type ModelIssue = 'empty' | 'format' | 'notEnabled'

/** ``refused``: the models held back (the Registry's `bedrock_refused`): an id the model check refuses there is no
 *  grant issue (its why is the check's, `checkRefuses`); the held Fable stays not enabled. */
export function modelIssue(draft: ModelDraft, enabled: readonly string[] | null = null,
  refused: Readonly<Record<string, string>> = {}): ModelIssue | null {
  if (draft.pick !== 'other') return null
  const id = draft.other.trim()
  if (id === '') return 'empty'
  if (!isModelId(id)) return 'format'
  const checkRefused = id !== BEDROCK_MODELS.fable && Object.hasOwn(refused, id)
  return enabled !== null && !isNamedChoice(id) && !enabled.includes(id) && !checkRefused ? 'notEnabled' : null
}

/** The Bedrock model a draft names on a native role (a named Bedrock choice's, or "Other model…"'s id), if any. */
export function draftModel(draft: ModelDraft): string | null {
  if (draft.pick === 'other') return draft.other.trim() || null
  return isNamedChoice(draft.pick) && isBedrockChoice(draft.pick) ? BEDROCK_MODELS[draft.pick] : null
}

/** Whether the model check refuses the draft's model here: the Registry's `bedrock_refused` holds it, on a role that
 *  may run on the native harness; never the held Fable, whose note (`HeldNote`) says its own why. */
export function checkRefuses(draft: ModelDraft, harness: RunHarness, refused: Readonly<Record<string, string>>): boolean {
  const model = draftModel(draft)
  return harness !== 'kiro' && model !== null && model !== BEDROCK_MODELS.fable && Object.hasOwn(refused, model)
}

/** (8.00.00) The Fable model a choice runs on Kiro, as the server's `model_choice.listed_fable` reads the key's
 *  listing: a typed id that names Fable and that the listing names (`fableModels`) runs itself; anything else, the
 *  listing's first Fable (`fable`, the Registry's `kiro.fable`; null: none). */
export function listedFableFor(choice: string | null, fable: string | null, fableModels: readonly string[]): string | null {
  return choice !== null && namesFable(choice) && fableModels.includes(choice) ? choice : fable
}

/** A Claude model's Bedrock id (its family, major and minor version), as the backend's `kiro_pin.py` reads one. */
const CLAUDE_MODEL = /^(?:[a-z]+\.)?anthropic\.claude-(opus|sonnet|haiku)-(\d+)(?:-(\d))?(?:-\d{8}-v\d+:\d+)?$/

/** Kiro's name for the Claude model a Bedrock id names (`claude-sonnet-5.5`); the id itself for any other model. */
export function kiroName(id: string): string {
  const found = CLAUDE_MODEL.exec(id)
  if (found === null) return id
  const [, family = '', major = '', minor] = found
  return minor === undefined ? `claude-${family}-${major}` : `claude-${family}-${major}.${minor}`
}

/** The model a choice runs on a harness: on Kiro its Kiro id ((8.00.00) Fable's the key's listed one, `kiroFable`, or
 * as it is while none is known; none: the role's default by Kiro's name), on the native harness its Bedrock id (the
 * role's default for none and for Auto). */
export function modelOn(choice: string | null, harness: ModelHarness, roleDefault: string,
  kiroFable: string | null = null): string {
  const named = isNamedChoice(choice) ? choice : null
  const given = choice === null || choice === '' ? null : choice
  return harness === 'kiro' ? kiroModelOn(named, given, roleDefault, kiroFable) : nativeModelOn(named, given, roleDefault)
}

/** {@link modelOn} on Kiro: a named choice's Kiro id, Fable's listed one, else the id by Kiro's name. */
function kiroModelOn(named: NamedModelChoice | null, given: string | null, roleDefault: string, kiroFable: string | null): string {
  if (named !== null) return isKiroChoice(named) ? KIRO_MODELS[named] : kiroFable ?? named
  if (given !== null && namesFable(given)) return kiroFable ?? given
  return kiroName(given ?? roleDefault)
}

/** {@link modelOn} on the native harness: a named choice's Bedrock id, the role's default for none and for Auto. */
function nativeModelOn(named: NamedModelChoice | null, given: string | null, roleDefault: string): string {
  if (named === null) return given ?? roleDefault
  if (named === 'auto') return roleDefault
  // (a GPT choice on the native harness is refused there: shown as it is)
  return isBedrockChoice(named) ? BEDROCK_MODELS[named] : named
}
