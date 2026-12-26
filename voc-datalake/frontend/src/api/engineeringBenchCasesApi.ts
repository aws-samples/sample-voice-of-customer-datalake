/**
 * @fileoverview (8.00.00, G251) A connection's own benchmark cases (administrators only, while the engineering agents are
 * on; `lambda/shared/agents_engineering_bench_routes.py`): `voc-bench/1` cases a coach's version for that connection is
 * measured on beside the shipped ones.
 * - `GET /agents/engineering/connections/<id>/benchmark-cases` → `{connection, cases: [{id, version, kind, title,
 *   retired, by, at}], max_live}`;
 * - `PUT /agents/engineering/connections/<id>/benchmark-cases/<case>` `{expected_version, case: {record, files}, reason?}`
 *   (a new version) or `{expected_version, retired: true, reason?}` (its retirement, a version of its own) → `{case}`.
 *   400 when the case does not load as the benchmark loads it, 409 when it changed since the screen read it.
 *
 * @module api/engineeringBenchCasesApi
 */
import { z } from 'zod'
import { fetchApi } from './client'
import { put } from './requestKit'

const text = z.string().catch('')
/** The live cases a connection runs at most when the answer does not say (connection_cases.py MAX_LIVE_CASES). */
const DEFAULT_MAX_LIVE = 10

const CaseLineSchema = z.object({
  id: z.string(),
  version: z.number().int().catch(0),
  kind: text,
  title: text,
  retired: z.boolean().catch(false),
  by: text,
  at: text,
})
export type BenchCaseLine = z.output<typeof CaseLineSchema>

const ListSchema = z.object({
  connection: text,
  cases: z.array(z.unknown()).catch([]),
  max_live: z.number().int().catch(DEFAULT_MAX_LIVE),
})

export interface BenchCases {
  connection: string
  cases: BenchCaseLine[]
  maxLive: number
}

/** The list read leniently: a line off its shape is left out, never the whole list. */
function parseList(raw: unknown): BenchCases {
  const parsed = ListSchema.safeParse(raw)
  if (!parsed.success) throw new Error('The benchmark cases were unreadable')
  const cases = parsed.data.cases.flatMap((line) => {
    const read = CaseLineSchema.safeParse(line)
    return read.success ? [read.data] : []
  })
  return { connection: parsed.data.connection, cases, maxLive: parsed.data.max_live }
}

const SavedSchema = z.object({ case: CaseLineSchema })

function parseSaved(raw: unknown): BenchCaseLine {
  const parsed = SavedSchema.safeParse(raw)
  if (!parsed.success) throw new Error('The answer to the change was unreadable')
  return parsed.data.case
}

/** A case as its form sends it: its `case.json` record and its fixture's files, by repository path. */
export interface BenchCaseBody {
  record: Record<string, unknown>
  files: Record<string, string>
}

/** What a change sends: a new version (`case`) or the retirement, on the version the screen showed. */
export type BenchCaseChange =
  | { expected_version: number; case: BenchCaseBody; reason?: string }
  | { expected_version: number; retired: true; reason?: string }

const casesPath = (connection: string) =>
  `/agents/engineering/connections/${encodeURIComponent(connection)}/benchmark-cases`

export const engineeringBenchCasesKeys = {
  list: (connection: string) => ['engineering-benchmark-cases', connection] as const,
}

export const engineeringBenchCasesApi = {
  list: async (connection: string): Promise<BenchCases> => parseList(await fetchApi<unknown>(casesPath(connection))),
  save: async (connection: string, caseId: string, change: BenchCaseChange): Promise<BenchCaseLine> =>
    parseSaved(await fetchApi<unknown>(`${casesPath(connection)}/${encodeURIComponent(caseId)}`, put(change))),
}
