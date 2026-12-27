/**
 * @fileoverview (8.00.00, G251) What the benchmark case form checks before it sends (BenchmarkCaseForm.tsx): a case id
 * of the benchmark's shape and the case as JSON, `{record, files}` (its `case.json` record, its fixture's files as text
 * by repository path, 1 to 100 of them). The server then loads it exactly as the benchmark does and says why when it does not.
 *
 * @module pages/Agents/benchmarkCaseRules
 */
import { z } from 'zod'
import { jsonOrUndefined } from '../../assistant/parseJson'
import type { BenchCaseBody } from '../../api/engineeringBenchCasesApi'

/** A case id as the benchmark names one (lambda/engineering/benchmark/limits.py CASE_ID): lower case letters, digits
 * and hyphens, at most 63, or a workspace id's shape (`ws_` and a ULID). */
const CASE_ID = /^(?:[a-z0-9][a-z0-9-]{0,62}|ws_[0-7][0-9A-HJKMNP-TV-Z]{25})$/
/** The fixture files one connection case holds at most (lambda/engineering/benchmark/exchange.py MAX_CASE_FILES). */
const MAX_CASE_FILES = 100

const CaseBodySchema = z.strictObject({
  record: z.record(z.string(), z.unknown()),
  files: z.record(z.string(), z.string()),
})

export type BenchCaseProblem = 'id' | 'json' | 'shape'

type ReadCase = { ok: true; body: BenchCaseBody } | { ok: false; problem: BenchCaseProblem }

/** The form's id and JSON text as the case it sends, or the first problem with them. */
export function readBenchCase(id: string, json: string): ReadCase {
  if (!CASE_ID.test(id)) return { ok: false, problem: 'id' }
  // JSON text never parses to undefined: undefined is text that is not JSON.
  const raw = jsonOrUndefined(json)
  if (raw === undefined) return { ok: false, problem: 'json' }
  const parsed = CaseBodySchema.safeParse(raw)
  const fileCount = parsed.success ? Object.keys(parsed.data.files).length : 0
  if (!parsed.success || fileCount === 0 || fileCount > MAX_CASE_FILES) return { ok: false, problem: 'shape' }
  return { ok: true, body: { record: { ...parsed.data.record, id }, files: parsed.data.files } }
}
