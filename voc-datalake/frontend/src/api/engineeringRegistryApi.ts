/**
 * @fileoverview The Registry, the quality gates and the templates' source text (7.52.00, administrators only, while the
 * engineering agents are on; `lambda/shared/agents_engineering_registry_routes.py`):
 * - `GET /agents/engineering/registry?connection=` → `{month, connection, cards}`: every role's card (`kind: 'role'`,
 *   composed on the server for the scope's skill head: its template, skill, model, tools, gates, inputs and outputs,
 *   caps, scorecard on a connection, the month's spend, 7.56.00 the library skills its role uses), then the cards made
 *   from a skill (`kind: 'card'`, its base role's library skills);
 * - `GET …/registry/<card>?connection=` → `{card, versions, events}`, read as its card and versions (a role's card has
 *   neither);
 * - 7.58.00: each card's model choice (its role's, deployment-wide: `model_choice`, who set it and when; null for its
 *   card's model, a card naming no choice) and the harness its role runs on here (`runs_on`), and beside the cards the Bedrock
 *   models the deployment grants and prices (`bedrock_enabled`) and what a Kiro credit costs here
 *   (`kiro_credit_price_usd`, the cost caps' price for a Kiro role's credits); `PUT …/registry/<role>/model` `{model}` sets a role's
 *   choice (null: back to its default), 400 in the server's words for an id off its shape or one not enabled;
 * - `POST …/registry/cards` `{from_skill: {role, connection?, version}, slug, purpose, title?, model?, caps?,
 *   expected_version?}` → 201 `{card}`; 400 a bad body, 404 no such skill version, 409 a proposal, a bad model or tool,
 *   a slug taken or a stale `expected_version`, each in the server's words;
 * - `GET …/gates?connection=` → the gate packs (steps with their messages and their vacuous-pass rule, tools, image
 *   pins, network, briefs) with, for a connection, each pack's tools' versions as its newest gate record holds them;
 *   the owner's briefs WITHOUT their text (gap N), the gate's stop reasons, who runs a gate that names nobody;
 * - `GET …/gates/briefs/<id>` → one brief with its text (45-156 KB; 404 for none);
 * - `GET …/templates/<kind>/<id>/source` → a template's source text as the repository holds it (gap S: a role's
 *   SKILL.md with its front-matter, its agent.yaml, a flow's YAML, a brief), read only.
 *
 * Every text is the server's as data: the screens show it through the document component (safe Markdown, or the code
 * view), never as HTML. The card, gate pack, step, brief and stop schemas are the one reading of these answers: the
 * flow canvas's client (flowSetupApi.ts, 8.00.00) builds its views from them.
 *
 * @module api/engineeringRegistryApi
 */
import { z } from 'zod'
import { fetchApi } from './client'
import { eachOf, parseEach } from './lenientFields'
import { post, put } from './requestKit'
import { isRecord } from '../lib/typeGuards'

const text = z.string().catch('')
const maybeText = z.string().nullable().catch(null)
const count = z.number().int().nonnegative().catch(0)
const rate = z.number().min(0).max(1).nullable().catch(null)
const names = z.array(z.string()).catch([])
/** (7.614.00) Model id to why it is held back here (`bedrock_refused`); anything off that shape is none. */
const refusals = z.record(z.string(), z.string()).catch({})
/** (7.614.00) The recorded data retention mode (`fable_retention_mode`); anything else is `unknown`. */
const retentionMode = z.string().min(1).catch('unknown')
/** (7.58.00) USD per Kiro credit: 0 to 10, as the stack takes it (`-c engineeringKiroCreditPrice`). */
const creditPrice = z.number().min(0).max(10).nullable().catch(null)

/** (7.615.00) A role's Kiro main and backup (the card's `kiro`). */
const KiroPickSchema = z.object({
  defaults: z.object({ main: z.string(), backup: z.string() }),
  main: maybeText,
  backup: maybeText,
  not_listed: names,
  on_kiro: z.boolean().catch(false),
  listed_at: maybeText,
  /** (7.616.00) Whether a Kiro key is stored at all: the role's line tells no key from a key not listed yet. */
  key_set: z.boolean().catch(false),
  /** (8.00.00) The Fable model the key's listing names, which a Fable choice for a role on Kiro runs; null for none. */
  fable: maybeText,
  /** (8.00.00) Every listed name that names Fable, in the listing's order: a Fable id typed as Kiro lists it runs
   *  itself (the server's `model_choice.listed_fable`). */
  fable_models: names,
})

/** The skill a card runs: the store's version the scope resolves to, or the role's bundled template. */
const SkillSchema = z.object({
  source: z.enum(['store', 'template']).catch('store'),
  label: text,
  /** '' for the shared skills (a made card's), a connection's id, or null (the template). */
  connection: maybeText,
  version: z.number().int().positive().nullable().catch(null),
  status: maybeText,
  /** Who wrote the version: `template`, `person`, `agent` (the coach). */
  provenance: maybeText,
  template_version: z.number().int().nullable().catch(null),
  /** Skills' "Template updated": the role's template is newer than every version of the scope seeded from one. */
  template_newer: z.boolean().catch(false),
})

const IoSchema = z.object({
  name: z.string(), from: text, required: z.boolean().catch(false), schema: text, kind: text, recorded_on: text, trust: text,
})
export type CardIo = z.output<typeof IoSchema>

const ScorecardSchema = z.object({
  label: text, runs: count, pass_rate: rate, tasks_done: count, tasks_failed: count, needs_human: count,
  cost_usd: z.number().nonnegative().catch(0), since: text, until: text,
})
const SpendSchema = z.object({
  month: text, usd: z.number().nonnegative().catch(0), tokens_in: count, tokens_out: count,
  microvm_seconds: z.number().nonnegative().catch(0),
})
const HeadSchema = z.object({ source: text, own: z.boolean().catch(false), label: text, connection: maybeText,
  version: z.number().int().positive().nullable().catch(null) })

export const CardSchema = z.object({
  kind: z.enum(['role', 'card']),
  id: z.string().min(1),
  /** A made card's version (a role's card has none). */
  version: z.number().int().positive().nullable().catch(null),
  base_role: text,
  title: text,
  purpose: text,
  launchable: z.boolean().catch(true),
  template: z.object({ version: count, label: text, digest: text }).nullable().catch(null),
  skill: SkillSchema,
  model: text,
  /** (7.607.00) The effort the skill it runs names (its card's `model.effort`), null for its model's own level. */
  effort: z.enum(['low', 'medium', 'high', 'xhigh', 'max']).nullable().catch(null),
  tools: names,
  /** 7.56.00: the library skills its role uses (engineeringSkillLibraryApi.ts), [] for none. */
  skills: names,
  harness: text,
  caps: z.record(z.string(), z.number()).catch({}),
  inputs: eachOf(IoSchema),
  outputs: eachOf(IoSchema),
  gates: z.object({ packs: names }).nullable().catch(null),
  scorecard: ScorecardSchema.nullable().catch(null),
  spend: SpendSchema.nullable().catch(null),
  heads_by_connection: z.record(z.string(), HeadSchema).catch({}),
  created_by: text,
  created_at: text,
  /** (7.58.00) The model its role runs on, as an administrator chose it for the deployment (pages/Agents/modelChoice.ts:
   *  `auto`, `opus`, `sonnet`, `haiku` or another id), null for the role's default; who chose it and when. */
  model_choice: maybeText,
  model_choice_updated_at: maybeText,
  model_choice_updated_by: maybeText,
  /** (7.58.00) The harness this deployment runs its role on (`-c engineeringHarness`). */
  runs_on: z.enum(['native', 'kiro']).catch('native'),
  /** (7.615.00) Its role's Kiro main and backup under the key's stored listing (engineering/kiro_models.py): its card's
   *  defaults, the two the listing has (null when not), the defaults it does not list and when the key was listed;
   *  null for a role with no Kiro defaults (the coach) or an answer without it. */
  kiro: KiroPickSchema.nullable().catch(null),
})
export type RegistryCard = z.output<typeof CardSchema>

export interface RegistryCardDetail {
  card: RegistryCard
  /** A made card's versions, newest first (none for a role's card). */
  versions: RegistryCard[]
  /** (7.58.00) The Bedrock models this deployment grants and prices: what a native role may run on. */
  bedrockEnabled: string[]
  /** (7.614.00) The models granted and priced here but held back for the account's Bedrock data retention (Fable 5.2
   *  until it reads aws_review), each with why (`bedrock_refused`): shown greyed on a native role. The server's why only
   *  marks the model held: the note shown is the locale's (`modelChoice.issues.fableRetention`), the mode in it. */
  bedrockRefused: Readonly<Record<string, string>>
  /** (7.614.00) The account's Bedrock data retention mode the deployment recorded (`fable_retention_mode`), which the
   *  greyed note names; `unknown` when the answer says none. */
  fableRetentionMode: string
  /** (7.58.00) What a Kiro credit costs here, in USD (`kiro_credit_price_usd`, `-c engineeringKiroCreditPrice`): a
   *  Kiro role's credits are counted at it in the cost caps; null when the answer names none. */
  kiroCreditPrice: number | null
}

/** (7.58.00) A role's model choice as saved. */
export interface SavedModelChoice {
  role: string
  model_choice: string | null
  updated_at: string | null
  updated_by: string | null
}

const SavedModelSchema = z.object({
  role: z.string().min(1), model_choice: maybeText, updated_at: maybeText, updated_by: maybeText,
})

export const StepSchema = z.object({
  id: z.string(),
  language: text,
  name: text,
  /** `setup`, `lint`, `types`, `test` … */
  kind: text,
  argv: names,
  timeout_s: count,
  /** When the step applies: any of these markers in the repository (`{file}`, `{dir}`, `{glob}` …). */
  when_any: z.array(z.record(z.string(), z.unknown())).catch([]),
  empty_exit_codes: z.array(z.number()).catch([]),
  expect_output: text,
  messages: z.array(z.object({ status: text, reason: text, of: text })).catch([]),
  /** The vacuous-pass rule in words (how it fails when it checked nothing), or null. */
  looked_at_nothing: maybeText,
})
export type GateStep = z.output<typeof StepSchema>

export const PackSchema = z.object({
  id: z.string(),
  name: text,
  languages: names,
  image: z.record(z.string(), z.string()).catch({}),
  network: names,
  tools: z.array(z.object({ name: z.string(), version_argv: names })).catch([]),
  steps: eachOf(StepSchema),
  briefs: names,
  /** The tools' versions a connection's newest gate record holds (with `?connection=`), else null. */
  recorded: z.object({ tool_versions: z.record(z.string(), z.string()).catch({}), run_id: maybeText, at: maybeText })
    .nullable().catch(null),
})
export type GatePack = z.output<typeof PackSchema>

export const BriefSchema = z.object({ id: z.string().min(1), path: text, packs: names, digest: text, bytes: count })
export type GateBrief = z.output<typeof BriefSchema>
const BriefTextSchema = BriefSchema.extend({ text: z.string() })
export type GateBriefText = z.output<typeof BriefTextSchema>

export const StopSchema = z.object({ code: z.string(), decision: text, actions: names, text_key: text, text })
export type GateStop = z.output<typeof StopSchema>

export interface QualityGates {
  packs: GatePack[]
  briefs: GateBrief[]
  ownGate: { file: string; argv: string[]; timeout_s: number } | null
  defaults: Record<string, string>
  stops: GateStop[]
}

const OwnGateSchema = z.object({ file: text, argv: names, timeout_s: count }).nullable().catch(null)

/** The kinds of template whose source text the server reads from the bundle. */
const SOURCE_KINDS = ['skill', 'card', 'flow', 'brief'] as const
export type SourceKind = (typeof SOURCE_KINDS)[number]
const SourceSchema = z.object({
  kind: z.enum(SOURCE_KINDS), id: z.string(), path: text, text: z.string(), digest: text,
  template_version: z.number().int().nullable().catch(null),
})
export type TemplateSource = z.output<typeof SourceSchema>

/** What making a card from a skill sends. */
export interface CreateCardBody {
  from_skill: { role: string; connection?: string; version: number }
  slug: string
  purpose: string
  title?: string
  caps?: Record<string, number>
  /** 0 or left out: a new card; else the version of the card the screen read (its next version). */
  expected_version?: number
}

/** An answer with no list where the list should be is an error, never "no cards" (a false statement). */
function answerList(raw: unknown, name: string, what: string): unknown[] {
  if (!isRecord(raw) || !Array.isArray(raw[name])) throw new Error(`The ${what} answer was unreadable`)
  return raw[name]
}

export function parseRegistry(raw: unknown): RegistryCard[] {
  return parseEach(CardSchema, answerList(raw, 'cards', 'Registry'))
}

/** (7.607.00) What a run's model field may offer here: the harness each launchable role runs on, by role, and the
 *  Bedrock models the deployment grants and prices (the listing's `runs_on` and `bedrock_enabled`); (7.616.00) the
 *  ones held back for the account's data retention, with why, and the mode recorded (`bedrock_refused`,
 *  `fable_retention_mode`), which the field shows greyed as the Registry's role page does. */
export interface RunModelOffer {
  readonly runsOn: Readonly<Record<string, 'native' | 'kiro'>>
  readonly enabled: readonly string[]
  readonly refused: Readonly<Record<string, string>>
  readonly retentionMode: string
  /** (8.00.00) The Fable model the Kiro key's listing names (any card's `kiro.fable`: one listing per scope), which a
   *  run's Fable runs as on a role on Kiro; null when it names none (the start refuses Fable for such a role). */
  readonly kiroFable: string | null
}

export function parseRunModelOffer(raw: unknown): RunModelOffer {
  const record = isRecord(raw) ? raw : {}
  const roles = parseRegistry(raw).filter((card) => card.kind === 'role' && card.launchable)
  return { runsOn: Object.fromEntries(roles.map((card) => [card.id, card.runs_on])),
    enabled: names.parse(record.bedrock_enabled), refused: refusals.parse(record.bedrock_refused),
    retentionMode: retentionMode.parse(record.fable_retention_mode),
    kiroFable: roles.find((card) => card.kiro !== null)?.kiro?.fable ?? null }
}

export function parseCardDetail(raw: unknown): RegistryCardDetail {
  const card = CardSchema.safeParse(isRecord(raw) ? raw.card : undefined)
  if (!card.success) throw new Error('The Registry card answer was unreadable')
  const record = isRecord(raw) ? raw : {}
  return {
    card: card.data, versions: parseEach(CardSchema, record.versions), bedrockEnabled: names.parse(record.bedrock_enabled),
    bedrockRefused: refusals.parse(record.bedrock_refused),
    fableRetentionMode: retentionMode.parse(record.fable_retention_mode),
    kiroCreditPrice: creditPrice.parse(record.kiro_credit_price_usd),
  }
}

export function parseSavedModel(raw: unknown): SavedModelChoice {
  const parsed = SavedModelSchema.safeParse(raw)
  if (!parsed.success) throw new Error('The answer to saving the model was unreadable')
  return parsed.data
}

export function parseGates(raw: unknown): QualityGates {
  const packs = parseEach(PackSchema, answerList(raw, 'packs', 'quality gates'))
  const record = isRecord(raw) ? raw : {}
  const defaults = z.record(z.string(), z.string()).catch({}).parse(record.defaults)
  return {
    packs, briefs: parseEach(BriefSchema, record.briefs), ownGate: OwnGateSchema.parse(record.own_gate),
    defaults, stops: parseEach(StopSchema, record.stops),
  }
}

/** A brief read strictly: one without its text is an error, never an empty brief. */
export function parseBriefText(raw: unknown): GateBriefText {
  const parsed = BriefTextSchema.safeParse(raw)
  if (!parsed.success) throw new Error('The gate brief answer was unreadable')
  return parsed.data
}

export function parseTemplateSource(raw: unknown): TemplateSource {
  const parsed = SourceSchema.safeParse(raw)
  if (!parsed.success) throw new Error('The template source answer was unreadable')
  return parsed.data
}

function parseCreatedCard(raw: unknown): RegistryCard {
  const parsed = CardSchema.safeParse(isRecord(raw) ? raw.card : undefined)
  if (!parsed.success) throw new Error('The answer to making the card was unreadable')
  return parsed.data
}

/** `?connection=` ('' is the shared skills: no query). */
const scoped = (connection: string) => (connection === '' ? '' : `?${new URLSearchParams({ connection }).toString()}`)

const cardsListPath = (connection: string) => `/agents/engineering/registry${scoped(connection)}`
const cardPath = (card: string, connection: string) =>
  `/agents/engineering/registry/${encodeURIComponent(card)}${scoped(connection)}`
const modelPath = (role: string) => `/agents/engineering/registry/${encodeURIComponent(role)}/model`
const gatesPath = (connection: string) => `/agents/engineering/gates${scoped(connection)}`
const briefPath = (brief: string) => `/agents/engineering/gates/briefs/${encodeURIComponent(brief)}`
const sourcePath = (kind: SourceKind, id: string) =>
  `/agents/engineering/templates/${kind}/${encodeURIComponent(id)}/source`

export const engineeringRegistryKeys = {
  /** Every Registry read (what making a card makes stale). */
  all: () => ['engineering-registry'] as const,
  list: (connection: string) => ['engineering-registry', 'list', connection] as const,
  offer: () => ['engineering-registry', 'offer'] as const,
  card: (card: string, connection: string) => ['engineering-registry', 'card', card, connection] as const,
  gates: (connection: string) => ['engineering-gates', connection] as const,
  brief: (brief: string) => ['engineering-gates', 'brief', brief] as const,
  source: (kind: SourceKind, id: string) => ['engineering-templates', kind, id] as const,
}

export const engineeringRegistryApi = {
  list: async (connection: string): Promise<RegistryCard[]> =>
    parseRegistry(await fetchApi<unknown>(cardsListPath(connection))),
  /** (7.607.00) The shared roles' harnesses and the enabled models: what a run's model field offers. */
  offer: async (): Promise<RunModelOffer> => parseRunModelOffer(await fetchApi<unknown>(cardsListPath(''))),
  card: async (card: string, connection: string): Promise<RegistryCardDetail> =>
    parseCardDetail(await fetchApi<unknown>(cardPath(card, connection))),
  create: async (body: CreateCardBody): Promise<RegistryCard> =>
    parseCreatedCard(await fetchApi<unknown>('/agents/engineering/registry/cards', post(body))),
  /** (7.58.00) A role's model choice for the deployment (null: back to the role's default). */
  setModel: async (role: string, model: string | null): Promise<SavedModelChoice> =>
    parseSavedModel(await fetchApi<unknown>(modelPath(role), put({ model }))),
  gates: async (connection: string): Promise<QualityGates> =>
    parseGates(await fetchApi<unknown>(gatesPath(connection))),
  brief: async (brief: string): Promise<GateBriefText> =>
    parseBriefText(await fetchApi<unknown>(briefPath(brief))),
  source: async (kind: SourceKind, id: string): Promise<TemplateSource> =>
    parseTemplateSource(await fetchApi<unknown>(sourcePath(kind, id))),
}
