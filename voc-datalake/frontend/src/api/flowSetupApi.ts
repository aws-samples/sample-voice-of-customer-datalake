/**
 * @fileoverview What the flow canvas reads of the setup behind a step (7.52.00 C2; docs/ux part 5 §5.4, §5.5): the
 * Registry's cards (`GET /agents/engineering/registry[/<card>]?connection=`), the quality gates' packs with their
 * steps, tools and briefs (`GET …/gates?connection=`; a brief's text is the Registry's read, engineeringRegistryApi.ts)
 * and the assertions' closed vocabulary (`GET …/assertions`), as `lambda/shared/agents_engineering_registry_routes.py`
 * answers them. The Registry's pages (7.52.00 C3) read the same routes through engineeringRegistryApi.ts, whose card,
 * gate pack, step, brief and stop schemas are the one reading of these answers (8.00.00): the canvas's views are
 * built from them, with the few fields only the canvas reads (a card's broker operations, evals and palette step; a
 * step's markers by name; the packs' aliases and the gate's defaults).
 *
 * Administrators only, and only where the engineering agents are on (404 elsewhere): the inspector and the palette
 * ask only then, and a canvas without them still draws every step from its definition. Every read is lenient: an
 * unreadable field costs itself, never the panel.
 *
 * @module api/flowSetupApi
 */
import { z } from 'zod'
import { fetchApi } from './client'
import { BriefSchema, CardSchema, PackSchema, StepSchema, StopSchema } from './engineeringRegistryApi'
import { eachOf } from './lenientFields'
import { parsedAnswer as parsed } from './strictAnswer'

const text = z.string().catch('')
const maybeText = z.string().nullable().catch(null)
const maybeNumber = z.number().nullable().catch(null)
const strings = z.array(z.string()).catch([])
const record = z.record(z.string(), z.unknown()).catch({})

/** The agent step a card makes in a flow (the palette's drop). */
const CardNodeSchema = z.object({
  type: z.literal('agent'),
  data: z.object({ title: text, params: record }),
}).nullable().catch(null)

/**
 * A card of the Registry as the canvas reads it: a role's (`kind: role`, id = the role; every role has one, so a step
 * that names only a role resolves to it) or one made from an accepted skill version (`kind: card`, `<role>-<slug>` at
 * its version). The Registry's card schema (engineeringRegistryApi.ts) for every field the two read, plus what only
 * the canvas reads.
 */
const RegistryCardSchema = CardSchema.pick({
  kind: true, id: true, version: true, base_role: true, title: true, purpose: true, launchable: true, template: true,
  skill: true, model: true, tools: true, harness: true, caps: true, inputs: true, outputs: true, scorecard: true,
  spend: true,
}).extend({
  /** The broker operations its role's host allows (the inspector's "Host"). */
  broker_ops: strings,
  evals: strings,
  node: CardNodeSchema.optional().transform((value) => value ?? null),
})
export type RegistryCard = z.output<typeof RegistryCardSchema>

const RegistrySchema = z.object({ connection: text, cards: eachOf(RegistryCardSchema) })

/** A made card's answer: the card at its current version (its versions and events are the Registry page's). */
const CardAnswerSchema = z.object({ card: RegistryCardSchema })

/** A gate pack's step as the canvas reads it: the Registry's step, its markers (`when_any`: applies when any of these
 *  is in the repository, none: always) read by the names the canvas says. */
const GateStepSchema = StepSchema.extend({
  when_any: eachOf(z.object({ file: text, contains: text, npm_script: text })),
})
export type GateStep = z.output<typeof GateStepSchema>

/** A gate pack as the Registry reads it (its image pins, network, tools, briefs and, with `?connection=`, the tools'
 *  versions its newest gate record holds), its steps as the canvas reads them. */
const GatePackSchema = PackSchema.extend({ steps: eachOf(GateStepSchema) })
export type GatePack = z.output<typeof GatePackSchema>

/** An owner's brief, without its text (read on its own: engineeringRegistryApi.brief). */
export type { GateBrief } from './engineeringRegistryApi'

const GatesSchema = z.object({
  packs: eachOf(GatePackSchema),
  /** The two-language packs before 7.50.00, each standing for its two. */
  aliases: z.record(z.string(), strings).catch({}),
  own_gate: z.object({ file: text }).catch({ file: '' }),
  briefs: eachOf(BriefSchema),
  /** Who runs a gate that names nobody (`gate-runner@latest`, `final-go@latest`). */
  defaults: z.object({ runner: z.string().catch('gate-runner@latest'), final_go: z.string().catch('final-go@latest') })
    .catch({ runner: 'gate-runner@latest', final_go: 'final-go@latest' }),
  /** Why a gate stops at a person: a code, its text key (`gates.stops.<code>`) and the English words. */
  stops: eachOf(StopSchema),
  connection: maybeText.optional().transform((value) => value ?? null),
})
export type GatesView = z.output<typeof GatesSchema>

/** One argument of an assertion: `role` (a role id), `integer` (with its bounds) or text. */
const AssertionArgSchema = z.object({ name: z.string().min(1), type: text, minimum: maybeNumber, maximum: maybeNumber })

/** One check of the vocabulary: what it asks, its text keys, its arguments, the steps it is checked on, its `on_fail`s. */
const AssertionCheckSchema = z.object({
  check: z.string().min(1),
  asks: text,
  label_key: text,
  description_key: text,
  args: eachOf(AssertionArgSchema),
  /** The step types (or `learn`, Start's Learn) it is checked on. */
  kinds: strings,
  on_fail: strings,
})
export type AssertionCheck = z.output<typeof AssertionCheckSchema>

const VocabularySchema = z.object({
  checks: eachOf(AssertionCheckSchema),
  on_fail: eachOf(z.object({ id: z.string().min(1), means: text })),
  default_on_fail: z.string().catch('block'),
  max: z.number().int().positive().catch(10),
  roles: strings,
})
export type AssertionVocabulary = z.output<typeof VocabularySchema>

const scoped = (route: string, connection: string | null): string =>
  (connection === null || connection === '' ? route : `${route}?${new URLSearchParams({ connection }).toString()}`)

const REGISTRY = '/agents/engineering/registry'
const GATES = '/agents/engineering/gates'

export const flowSetupKeys = {
  registry: (connection: string | null) => ['flow-setup', 'registry', connection ?? ''] as const,
  card: (card: string, connection: string | null) => ['flow-setup', 'card', card, connection ?? ''] as const,
  gates: (connection: string | null) => ['flow-setup', 'gates', connection ?? ''] as const,
  assertions: () => ['flow-setup', 'assertions'] as const,
}

export const flowSetupApi = {
  /** Every card of the Registry for the scope (`connection` null: the shared skills). */
  registry: async (connection: string | null): Promise<RegistryCard[]> =>
    parsed(RegistrySchema, await fetchApi<unknown>(scoped(REGISTRY, connection)), 'Registry').cards,

  /** One card: a role's (`{card}`) or a made card at its current version (`{card, versions, events}`). */
  card: async (card: string, connection: string | null): Promise<RegistryCard> =>
    parsed(CardAnswerSchema, await fetchApi<unknown>(scoped(`${REGISTRY}/${encodeURIComponent(card)}`, connection)), 'card').card,

  gates: async (connection: string | null): Promise<GatesView> =>
    parsed(GatesSchema, await fetchApi<unknown>(scoped(GATES, connection)), 'gates'),


  assertions: async (): Promise<AssertionVocabulary> =>
    parsed(VocabularySchema, await fetchApi<unknown>('/agents/engineering/assertions'), 'assertions'),
}

/** A step's card reference (`params.card`, `<card>@v<n>`), split; null for none. A step without one uses the role's card. */
export function parseCardRef(ref: unknown): { card: string; version: number } | null {
  const match = typeof ref === 'string' ? /^([a-z][a-z0-9-]{0,63})@v([1-9]\d{0,5})$/.exec(ref) : null
  return match === null ? null : { card: match[1] ?? '', version: Number(match[2]) }
}
