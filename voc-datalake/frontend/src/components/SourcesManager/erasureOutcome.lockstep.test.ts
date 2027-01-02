/**
 * The erasure reports the web app and the API compute alike (8.00.00, tenet 4): every case of the one fixture
 * (lambda/shared/test/fixtures/erasure_reports.json, which lambda/shared/test/test_erasure_outcome.py runs through the
 * API's rules) through `jobReport`, each job read as the list reads it; and the API's report, when a row carries one,
 * is the one the panels show (`reportOf`).
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { z } from 'zod'
import { at, defined } from '@test/defined'
import { normalizeErasureJobs } from '../../api/sourceProfilesApi'
import { jobReport } from './erasureOutcome'
import { reportOf, serverReport } from './erasureServerReport'

const FIXTURE = join(__dirname, '../../../../lambda/shared/test/fixtures/erasure_reports.json')
const FixtureSchema = z.object({
  cases: z.array(z.object({ name: z.string(), jobs: z.array(z.unknown()), reports: z.record(z.string(), z.unknown()) })),
})
const { cases } = FixtureSchema.parse(JSON.parse(readFileSync(FIXTURE, 'utf8')))

/** A report as JSON carries it: snake-cased `rerun_done`, no key whose value is undefined. */
function asJson(report: ReturnType<typeof jobReport>): unknown {
  return JSON.parse(JSON.stringify({ steps: report.steps, resolved: report.resolved, rerun_done: report.rerunDone,
    outcome: report.outcome }))
}

describe('the erasure reports, in step with the API', () => {
  const each = cases.flatMap((one) => Object.entries(one.reports).map(([jobId, expected]) =>
    ({ name: `${one.name}: ${jobId}`, jobs: normalizeErasureJobs({ jobs: one.jobs }), jobId, expected })))

  it.each(each)('$name', ({ jobs, jobId, expected }) => {
    const job = defined(jobs.find((one) => one.job_id === jobId), `the fixture's job ${jobId}`)
    expect(asJson(jobReport(job, jobs))).toStrictEqual(expected)
  })

  it('reads every fixture report as the API sends it', () => {
    for (const { expected } of each) expect(serverReport(expected)).not.toBeNull()
  })
})

describe('reportOf', () => {
  /** One completed erasure job as the list reads it. */
  const cleanJob = () => at(normalizeErasureJobs({ jobs: [{ job_id: 'er_000000000001', status: 'completed', field: 'author',
    value_hash: 'h', created_at: '2026-12-01T10:00:00Z', finished_at: '2026-12-01T10:05:00Z' }] }), 0, 'the normalized fixture jobs')

  it("shows the API's report when the row carries one, though the panel's own rules would say otherwise", () => {
    const clean = cleanJob()
    const report = { steps: [{ kind: 'filesToReview' }], resolved: [], rerun_done: false, outcome: 'filesToReview' }
    expect(reportOf({ ...clean, report }, [])).toStrictEqual(
      { steps: [{ kind: 'filesToReview' }], resolved: [], rerunDone: false, outcome: 'filesToReview' })
  })

  it('applies the rules itself to a row without a readable report', () => {
    const clean = cleanJob()
    expect(reportOf({ ...clean, report: { outcome: 'something new' } }, []).outcome).toBe('completed')
    expect(reportOf(clean, []).outcome).toBe('completed')
  })
})
