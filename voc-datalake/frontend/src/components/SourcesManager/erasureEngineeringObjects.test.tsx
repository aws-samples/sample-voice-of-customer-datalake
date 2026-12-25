/**
 * @fileoverview 7.582.00 (TENETS.md D5): an erasure by email deletes, in the engineering bucket, every version of the
 * files of the ended engineering runs that named the person (lambda/jobs/retention/engineering_objects.py). The job's
 * details show how many versions holding data it deleted (`engineering_objects_erased`), once above 0. The owner's
 * "Fix it first" (12-13): an erasure deletes the voice sessions whose evidence cites what it erased, every version of
 * their files (lambda/jobs/retention/voice_scratch.py), shown the same way (`voice_sessions_erased`).
 */
import { describe, expect, it } from 'vitest'
import { screen } from '@testing-library/react'
import { normalizeErasureJobs } from '../../api/sourceProfilesApi'
import { COMPLETED_EMAIL_ERASURE, renderErasureDetailsWith } from '../../test/erasureJobDetails'

const ROW = COMPLETED_EMAIL_ERASURE
const SHOWN = 'Engineering run files deleted, every version of each (a run that named the person): 12'

const shownWith = renderErasureDetailsWith

/** A counter's whole text, `label` then any count: the label matched as written, every regex metacharacter in it
 *  escaped (7.610.00; CodeQL js/incomplete-sanitization: escaping only `()` let a `.` or a `+` match more than it). */
const anyCount = (label: string) => new RegExp(`^${label.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}[\\d,]+$`)

describe('the counter pattern', () => {
  it('matches the label with any count, and the label alone', () => {
    const pattern = anyCount('Files deleted (e.g. a run+its copy): ')
    expect([
      pattern.test('Files deleted (e.g. a run+its copy): 1,200'),
      pattern.test('Files deleted (eXg. a run+its copy): 12'),
      pattern.test('Files deleted (e.g. a runnits copy): 12'),
    ]).toStrictEqual([true, false, false])
  })
})

describe('an erasure\'s engineering run files', () => {
  it('reads the count from the job row, absent or malformed reading as 0', () => {
    const [counted, absent, odd] = normalizeErasureJobs({ jobs: [
      { job_id: 'er_a', ...ROW, engineering_objects_erased: 12 },
      { job_id: 'er_b', ...ROW },
      { job_id: 'er_c', ...ROW, engineering_objects_erased: 'twelve' },
    ] })
    expect([counted, absent, odd].map((each) => each?.engineering_objects_erased)).toStrictEqual([12, 0, 0])
  })

  it('shows the versions deleted', () => {
    shownWith({ engineering_objects_erased: 12 })
    expect(screen.getByText(SHOWN)).toBeInTheDocument()
  })

  it('shows nothing at 0', () => {
    shownWith({})
    // The counter's whole text with any count, so a label change cannot pass it by changing its start.
    expect(screen.queryByText(anyCount(SHOWN.replace(/12$/, '')))).not.toBeInTheDocument()
    expect(screen.queryByText(SHOWN)).not.toBeInTheDocument()
  })
})

describe('an erasure\'s voice sessions', () => {
  const VOICE = 'Voice sessions deleted, every version of their files (their evidence cited an erased review): 3'

  it('reads the count from the job row, absent or malformed reading as 0', () => {
    const [counted, absent, odd] = normalizeErasureJobs({ jobs: [
      { job_id: 'er_a', ...ROW, voice_sessions_erased: 3 },
      { job_id: 'er_b', ...ROW },
      { job_id: 'er_c', ...ROW, voice_sessions_erased: 'three' },
    ] })
    expect([counted, absent, odd].map((each) => each?.voice_sessions_erased)).toStrictEqual([3, 0, 0])
  })

  it('shows the sessions deleted', () => {
    shownWith({ voice_sessions_erased: 3 })
    expect(screen.getByText(VOICE)).toBeInTheDocument()
  })

  it('shows nothing at 0', () => {
    shownWith({})
    expect(screen.queryByText(/^Voice sessions deleted/)).not.toBeInTheDocument()
  })
})
