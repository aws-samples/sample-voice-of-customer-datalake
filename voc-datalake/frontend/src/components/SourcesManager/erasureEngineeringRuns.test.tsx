/**
 * @fileoverview 7.526.00 (TENETS.md D5): an erasure's engineering runs still under way have their own flag on the
 * job's row, `engineering_runs_complete` (lambda/jobs/retention/runs.py `board_ballots_fields`), and their own step in
 * the panel: stop or finish each run that names the person, then submit the erasure again. From 7.499.00 to 7.525.00
 * such a run made `board_ballots_complete` false, so the panel said the prioritization ballots were not fully erased
 * and asked for a rerun for them. A later completed run of the same erasure proves the step done by the flag true.
 * (7.582.00's landing review) An ended run held back by a child run still under way (it reads the run's seeds) is
 * counted apart, `engineering_runs_held_by_child`, its holding children named (`engineering_runs_holding`): a step of
 * its own that says which runs to wait for or stop.
 */
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ErasureJobDetails } from './erasureParts'
import { normalizeErasureJob, normalizeErasureJobs } from '../../api/sourceProfilesApi'
import { jobReport } from './erasureOutcome'

/** A completed deployment erasure by email that needs nothing else: its participants, projects and ballots done. */
const ROW = { status: 'completed', field: 'email', value_hash: 'h', participants_walked: true,
  participants_complete: true, deployment_projects_walked: true, pins_walked: true, board_ballots_walked: true,
  board_ballots_complete: true }

function job(id: string, fields: Record<string, unknown>) {
  const read = normalizeErasureJob({ job: { job_id: id, ...ROW, ...fields } })
  if (read === null) throw new Error('the fixture job did not normalize')
  return read
}

const LIVE = { engineering_runs_complete: false, engineering_runs_under_way: 2 }

describe('an erasure\'s engineering runs still under way', () => {
  it('reads the flag from the job row, absent or malformed reading as unknown', () => {
    const rows = normalizeErasureJobs({ jobs: [
      { job_id: 'er_a', ...ROW, engineering_runs_complete: false },
      { job_id: 'er_b', ...ROW, engineering_runs_complete: true },
      { job_id: 'er_c', ...ROW },
      { job_id: 'er_d', ...ROW, engineering_runs_complete: 'no' },
    ] })
    expect(rows.map((each) => each.engineering_runs_complete)).toStrictEqual([false, true, undefined, undefined])
  })

  it('asks for the runs to end, then a rerun, as a step of its own and not the ballots\'', () => {
    const report = jobReport(job('er_live', LIVE))
    expect(report.steps).toStrictEqual([{ kind: 'engineeringRuns', runs: 2 }])
    expect(report.outcome).toBe('rerun')
  })

  it('says so in the job\'s details', () => {
    const live = job('er_live', LIVE)
    render(<ErasureJobDetails job={live} report={jobReport(live)} />)
    expect(screen.getByText(/^2 engineering runs that name this person were still under way/)).toBeInTheDocument()
    expect(screen.queryByText(/prioritization ballots were not fully erased/)).not.toBeInTheDocument()
  })

  it('is done once a later run of the same erasure reads the runs complete', () => {
    const first = job('er_live', { ...LIVE, created_at: '2026-12-09T10:00:00Z', finished_at: '2026-12-09T10:01:00Z' })
    const later = job('er_again', { engineering_runs_complete: true, created_at: '2026-12-09T11:00:00Z',
      finished_at: '2026-12-09T11:01:00Z' })
    const report = jobReport(first, [first, later])
    expect(report.resolved).toContain('engineeringRuns')
    expect(report.steps).toStrictEqual([])
    expect(report.rerunDone).toBe(true)
  })

  it('leaves a walk that did not end to the ballots\' rerun, with no runs line', () => {
    const unfinished = job('er_cut', { board_ballots_walked: false, board_ballots_complete: false,
      engineering_runs_complete: false })
    expect(jobReport(unfinished).steps).toStrictEqual([{ kind: 'boardBallots' }])
  })

  it('asks nothing of a row without the flag or with the runs complete', () => {
    expect([job('er_old', {}), job('er_done', { engineering_runs_complete: true })]
      .map((each) => jobReport(each).steps)).toStrictEqual([[], []])
  })
})

const HELD = { engineering_runs_complete: false, engineering_runs_held_by_child: 1,
  engineering_runs_holding: { count: 1, keys: ['01JE00000000000000000000C0'], more: false } }

describe('an erasure\'s engineering runs held back by a child run still under way', () => {
  it('reads the count and the holding runs from the job row', () => {
    const [held, odd] = normalizeErasureJobs({ jobs: [
      { job_id: 'er_a', ...ROW, ...HELD },
      { job_id: 'er_b', ...ROW, engineering_runs_held_by_child: 'one', engineering_runs_holding: 'C0' },
    ] })
    expect([held?.engineering_runs_held_by_child, held?.engineering_runs_holding?.keys]).toStrictEqual(
      [1, ['01JE00000000000000000000C0']])
    expect([odd?.engineering_runs_held_by_child, odd?.engineering_runs_holding]).toStrictEqual([0, undefined])
  })

  it('asks for the holding runs to end, then a rerun, as a step of its own naming them', () => {
    const report = jobReport(job('er_held', HELD))
    expect(report.steps).toStrictEqual([
      { kind: 'engineeringRunsHeld', runs: 1, holding: ['01JE00000000000000000000C0'], more: false }])
    expect(report.outcome).toBe('rerun')
  })

  it('names the holding run in the job\'s details, and marks a cut list', () => {
    const held = job('er_held', HELD)
    render(<ErasureJobDetails job={held} report={jobReport(held)} />)
    expect(screen.getByText(/^1 engineering run that names this person was left as it was: a run it restarted is still under way and reads its files \(01JE00000000000000000000C0\)/))
      .toBeInTheDocument()
    expect(jobReport(job('er_more', { ...HELD, engineering_runs_holding: { ...HELD.engineering_runs_holding, more: true } }))
      .steps).toStrictEqual([{ kind: 'engineeringRunsHeld', runs: 1, holding: ['01JE00000000000000000000C0'], more: true }])
  })

  it('is done once a later run of the same erasure reads the runs complete', () => {
    const first = job('er_held', { ...HELD, created_at: '2026-12-09T10:00:00Z', finished_at: '2026-12-09T10:01:00Z' })
    const later = job('er_again', { engineering_runs_complete: true, created_at: '2026-12-09T11:00:00Z',
      finished_at: '2026-12-09T11:01:00Z' })
    const report = jobReport(first, [first, later])
    expect(report.resolved).toContain('engineeringRunsHeld')
    expect(report.steps).toStrictEqual([])
  })
})
