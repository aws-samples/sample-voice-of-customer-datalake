/**
 * @fileoverview The engineering agents' memory, curated by an administrator (8.00.00, G204;
 * `lambda/shared/agents_engineering_memory_routes.py` over `lambda/engineering/agent_memory/`):
 * - `GET /agents/engineering/memory/<connection>` → the connection's memories (its repository's, then each role's
 *   lessons that has any) and how many wait for review;
 * - `GET …/memory/<connection>/<memory_id>?scope=&role=` → one memory and its every version, oldest first;
 * - `POST …/memory/<connection>` `{scope, role?, subject, kind, statement, review_by?}` → 201, approved at once;
 * - `POST …/<memory_id>/approve` `{scope, role?, version}`, `…/edit` `{scope, role?, base_version, statement?,
 *   review_by?}` (a new version, never an overwrite), `…/forget` and `…/restore` `{scope, role?}`;
 * - `POST …/memory/<connection>/retention` `{apply}` → what the pass hides (past its review, or a draft nobody
 *   approved), forgotten when `apply`: nothing is deleted.
 * A person's own memories are never here. Every statement is text: shown as text, never as HTML.
 *
 * @module api/engineeringMemoryApi
 */
import { z } from 'zod'
import { fetchApi } from './client'
import { eachOf } from './lenientFields'
import { parsedAnswer as strictly } from './strictAnswer'
import { post } from './requestKit'

const text = z.string().catch('')
const maybeText = z.string().nullable().catch(null)
const count = z.number().int().nonnegative().catch(0)

/** The scopes a person curates here (agent_memory/model.py: never a person's). */
export const MEMORY_SCOPES = ['repository', 'role'] as const
export type MemoryScope = (typeof MEMORY_SCOPES)[number]
/** What a memory is about, by scope (agent_memory/model.py KINDS_BY_SCOPE). */
export const MEMORY_KINDS: Readonly<Record<MemoryScope, readonly string[]>> = {
  repository: ['convention', 'reviewer_preference', 'recurring_bug', 'flaky_test', 'gate_catch'],
  role: ['lesson'],
}
/** Why the retention pass hides a memory (agent_memory/retention.py), '' when it keeps it. */
const DUE_REASONS = ['past_review', 'unapproved_draft'] as const
export const isDueReason = (value: string): value is (typeof DUE_REASONS)[number] => DUE_REASONS.some((due) => due === value)
/** A subject's length (knowledge/notes.py MAX_SUBJECT: a few lower-case words). */
export const MAX_SUBJECT = 80
/** The agent roles a lesson may be of (engineering/connectors/identity.py AGENT_ROLES). */
export const MEMORY_ROLES = ['mapper', 'understander', 'hunter', 'fixer', 'builder', 'committer', 'commit-reviewer',
  'gate-runner', 'pr-author', 'pr-reviewer', 'final-go', 'coordinator', 'plan-reviewer', 'coach'] as const
/** A statement's length (agent_memory/model.py MAX_STATEMENT). */
export const MAX_STATEMENT = 400

const MemorySchema = z.object({
  memory_id: z.string().min(1),
  scope: z.enum(MEMORY_SCOPES),
  role: maybeText,
  subject: text,
  kind: text,
  /** `proposed` (no approved version yet), `active` or `archived` (forgotten). */
  status: text,
  latest_version: count,
  approved_version: count,
  statement: text,
  latest_statement: text,
  confidence: z.number().catch(0),
  review_by: maybeText,
  confirmations: count,
  revision: count,
  created_at: text,
  updated_at: text,
  due: text,
})
export type AgentMemory = z.output<typeof MemorySchema>

const ScopeSchema = z.object({ scope: z.enum(MEMORY_SCOPES), role: maybeText, memories: eachOf(MemorySchema) })
export type MemoryScopeView = z.output<typeof ScopeSchema>

const ListSchema = z.object({ connection: z.string(), scopes: eachOf(ScopeSchema), pending: count })
type ConnectionMemory = z.output<typeof ListSchema>

const VersionSchema = z.object({
  version: z.number().int().positive(),
  status: text,
  statement: text,
  review_by: maybeText,
  provenance: z.object({ run_id: maybeText, task_id: maybeText, comment_url: maybeText, person: maybeText })
    .catch({ run_id: null, task_id: null, comment_url: null, person: null }),
  author: text,
  author_kind: text,
  base_version: count,
  created_at: text,
  approved_by: maybeText,
  approved_at: maybeText,
})
export type MemoryVersion = z.output<typeof VersionSchema>

const DetailSchema = z.object({ memory: MemorySchema, versions: eachOf(VersionSchema) })
type MemoryDetail = z.output<typeof DetailSchema>
const ChangedSchema = z.object({ memory: MemorySchema })
const PassSchema = z.object({ apply: z.boolean(), due: eachOf(MemorySchema), hidden: z.array(z.string()).catch([]),
  more: z.boolean().catch(false) })
export type RetentionPass = z.output<typeof PassSchema>

/** Where a memory lives: the repository's, or a role's lessons. */
export interface MemoryPlace {
  readonly scope: MemoryScope
  readonly role: string | null
}

const scopeBody = (place: MemoryPlace): Record<string, string> =>
  (place.scope === 'role' ? { scope: place.scope, role: place.role ?? '' } : { scope: place.scope })
const memoryPath = (connection: string) => `/agents/engineering/memory/${encodeURIComponent(connection)}`
const memoryDetailPath = (connection: string, memoryId: string, place: MemoryPlace) =>
  `${memoryPath(connection)}/${encodeURIComponent(memoryId)}?${new URLSearchParams(scopeBody(place)).toString()}`
/** One memory's change below its path (one literal per route, so each is named where it is called). */
const CHANGE_PATHS = {
  approve: (base: string) => `${base}/approve`,
  edit: (base: string) => `${base}/edit`,
  forget: (base: string) => `${base}/forget`,
  restore: (base: string) => `${base}/restore`,
} as const
export type MemoryChange = keyof typeof CHANGE_PATHS
const changePath = (connection: string, memoryId: string, change: MemoryChange) =>
  CHANGE_PATHS[change](`${memoryPath(connection)}/${encodeURIComponent(memoryId)}`)
const retentionPath = (connection: string) => `${memoryPath(connection)}/retention`

/** A memory an administrator writes: approved at once, its provenance them. */
export interface NewMemory extends MemoryPlace {
  readonly subject: string
  readonly kind: string
  readonly statement: string
}

export const engineeringMemoryKeys = {
  all: () => ['engineering-memory'] as const,
  connection: (connection: string) => ['engineering-memory', connection] as const,
  detail: (connection: string, memoryId: string) => ['engineering-memory', connection, memoryId] as const,
}

export const engineeringMemoryApi = {
  list: async (connection: string): Promise<ConnectionMemory> =>
    strictly(ListSchema, await fetchApi<unknown>(memoryPath(connection)), 'agent memory'),
  detail: async (connection: string, memoryId: string, place: MemoryPlace): Promise<MemoryDetail> =>
    strictly(DetailSchema, await fetchApi<unknown>(memoryDetailPath(connection, memoryId, place)), 'memory'),
  write: async (connection: string, memory: NewMemory): Promise<AgentMemory> =>
    strictly(ChangedSchema, await fetchApi<unknown>(memoryPath(connection), post({
      ...scopeBody(memory), subject: memory.subject, kind: memory.kind, statement: memory.statement,
    })), 'memory').memory,
  change: async (connection: string, memoryId: string, place: MemoryPlace, change: MemoryChange,
    fields: Readonly<Record<string, unknown>> = {}): Promise<AgentMemory> =>
    strictly(ChangedSchema, await fetchApi<unknown>(changePath(connection, memoryId, change),
      post({ ...scopeBody(place), ...fields })), 'memory').memory,
  retention: async (connection: string, apply: boolean): Promise<RetentionPass> =>
    strictly(PassSchema, await fetchApi<unknown>(retentionPath(connection), post({ apply })), 'retention pass'),
}
