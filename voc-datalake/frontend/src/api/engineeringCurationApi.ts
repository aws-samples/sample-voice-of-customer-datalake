/**
 * @fileoverview An administrator's curation of what the engineering agents read and spend (8.00.00, G204):
 * - `POST /agents/engineering/skills/<role>/versions/<n>/promote?connection=` `{expected_shared, instructions,
 *   examples, summary, reason?}` → 201: a connection's accepted version written again, in general terms, as the
 *   shared skill's next version, PROPOSED (an administrator accepts it as any other; 400 when it copies the
 *   connection's own lines, 409 when the shared version moved);
 * - `POST /agents/engineering/knowledge/<connection>/<package>/versions/<n>/edit` `{edits: [{kind, claim, citations?,
 *   subject?, replaces?}]}` → 201: a new draft of the pack, the administrator its author, approved as any draft;
 * - `POST /agents/engineering/<run_id>/caps` `{max_cost_usd?, max_tokens?, reason}` → the run's caps raised (only up,
 *   at most the deployment's `ceiling`, never past the flow's month under the hard cap), then the run is resumed;
 * - `GET /agents/engineering/learn?flow=&week=` → a flow's weekly cross-run Learn record (model text, labelled);
 *   `POST /agents/engineering/learn` `{flow}` → 202: this week's pass started now (409 `learn_off`, `already_ran`).
 *
 * @module api/engineeringCurationApi
 */
import { z } from 'zod'
import { fetchApi } from './client'
import { eachOf } from './lenientFields'
import { parsedAnswer as strictly } from './strictAnswer'
import { post } from './requestKit'
import { LineSchema } from './engineeringSkillsApi'
import type { SkillRole } from './engineeringSkillsApi'
import type { KnowledgeKind } from './engineeringKnowledgeApi'

const text = z.string().catch('')
const maybeNumber = z.number().nullable().catch(null)

/** What a promotion sends: the shared version the screen showed (0 for none) and the administrator's own text. */
interface PromoteBody {
  expected_shared: number
  instructions: string
  examples: { situation: string; action: string }[]
  summary: string
  reason?: string
}

const promotePath = (connection: string, role: SkillRole, version: number) =>
  `/agents/engineering/skills/${encodeURIComponent(role)}/versions/${String(version)}/promote?${new URLSearchParams({ connection }).toString()}`
const PromotedSchema = z.object({ version: LineSchema })

/** One claim of a person's pack edit, added (or in the place of the claim `replaces` names). */
interface PackEdit {
  kind: KnowledgeKind
  claim: string
  subject?: string
}

const packEditPath = (connection: string, segment: string, version: number) =>
  `/agents/engineering/knowledge/${encodeURIComponent(connection)}/${encodeURIComponent(segment)}/versions/${String(version)}/edit`
const DraftSchema = z.object({ version: z.object({ version: z.number().int().positive(), status: text }) })

const CapsSchema = z.object({ max_cost_usd: maybeNumber, max_tokens: maybeNumber })
const RaisedSchema = z.object({ caps: CapsSchema, was: CapsSchema, ceiling: CapsSchema })
type RaisedCaps = z.output<typeof RaisedSchema>
const capsPath = (runId: string) => `/agents/engineering/${encodeURIComponent(runId)}/caps`

/** What a raise sends: the caps raised (at least one) and why. */
export interface CapsRaise {
  max_cost_usd?: number
  max_tokens?: number
  reason: string
}

const LessonSchema = z.object({ role: text, statement: text })
const CoachSchema = z.object({
  role: text, why: text,
  add_instructions: z.union([z.string(), z.array(z.string())]).catch('').transform((value) => (Array.isArray(value) ? value.join('\n') : value)),
})
const LearnRecordSchema = z.object({
  flow: z.string(),
  week: z.string(),
  weeks: z.array(z.string()).catch([]),
  /** Why the record's texts are model text (the server's own words). */
  label: text,
  record: z.object({
    written_at: text,
    analysis: z.object({ outcome: text, convergence: text, failures: eachOf(z.object({ note: text })) })
      .catch({ outcome: '', convergence: '', failures: [] }),
    proposals: z.object({ lessons: eachOf(LessonSchema), coach: eachOf(CoachSchema) }).catch({ lessons: [], coach: [] }),
    spend: z.object({ cost_usd: text, cap_usd: z.string().nullable().catch(null) }).catch({ cost_usd: '', cap_usd: null }),
  }),
})
export type LearnRecord = z.output<typeof LearnRecordSchema>
const learnPath = (flow: string, week: string) =>
  `/agents/engineering/learn?${new URLSearchParams(week === '' ? { flow } : { flow, week }).toString()}`
const LearnStartedSchema = z.object({ flow: z.string(), week: z.string(), status: z.literal('asked') })

export const engineeringCurationKeys = {
  learn: (flow: string, week: string) => ['engineering-learn', flow, week] as const,
}

export const engineeringCurationApi = {
  promote: async (connection: string, role: SkillRole, version: number, body: PromoteBody): Promise<number> =>
    strictly(PromotedSchema, await fetchApi<unknown>(promotePath(connection, role, version), post(body)), 'promotion')
      .version.version,
  editPack: async (connection: string, segment: string, version: number, edits: readonly PackEdit[]): Promise<number> =>
    strictly(DraftSchema, await fetchApi<unknown>(packEditPath(connection, segment, version), post({ edits })), 'pack edit')
      .version.version,
  raiseCaps: async (runId: string, raise: CapsRaise): Promise<RaisedCaps> =>
    strictly(RaisedSchema, await fetchApi<unknown>(capsPath(runId), post(raise)), 'raise'),
  learn: async (flow: string, week: string): Promise<LearnRecord> =>
    strictly(LearnRecordSchema, await fetchApi<unknown>(learnPath(flow, week)), 'cross-run Learn'),
  startLearn: async (flow: string): Promise<string> =>
    strictly(LearnStartedSchema, await fetchApi<unknown>('/agents/engineering/learn', post({ flow })), 'Learn start').week,
}
