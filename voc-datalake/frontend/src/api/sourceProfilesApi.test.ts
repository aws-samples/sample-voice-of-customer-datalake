import { describe, expect, it } from 'vitest'
import {
  defaultSourceProfile, erasureEnded, isLiveErasure, normalizeErasableSources, normalizeErasureJob, normalizeErasureJobs,
  normalizeErasureList, normalizeSourceProfiles,
} from './sourceProfilesApi'

describe('normalizeSourceProfiles', () => {
  it('reads a full admin row as-is', () => {
    const row = {
      id: 'support_tickets', label: 'Support tickets', pii: 'redact', retention_days: 365,
      retention_legal_basis: 'DPA with vendor X, 12 months',
      restricted: true, dimension_defaults: { user_type: 'customer' }, tags: ['support'],
    }
    expect(normalizeSourceProfiles({ sources: [row] })).toStrictEqual([row])
  })

  it('reads a missing or blank retention legal basis as null (a profile saved before 6.00.00)', () => {
    const profiles = normalizeSourceProfiles({ sources: [
      { id: 'old', retention_days: 90 }, { id: 'blank', retention_days: 90, retention_legal_basis: '  ' },
    ] })
    expect(profiles.map((p) => p.retention_legal_basis)).toStrictEqual([null, null])
  })

  it('fills the contract defaults on the non-admin view', () => {
    expect(normalizeSourceProfiles({ sources: [{ id: 'sales_csv', restricted: false }] }))
      // (the restricted view carries no policy: it reads as allow; a new profile's default is redact since 7.122.00)
      .toStrictEqual([defaultSourceProfile('sales_csv', 'sales_csv', 'allow')])
  })

  it('reads junk policy and retention as allow / keep forever, and drops rows without an id', () => {
    const [profile, ...rest] = normalizeSourceProfiles({ sources: [{ id: 'x', pii: 'maybe', retention_days: 'soon' }, { label: 'no id' }] })
    expect(profile?.pii).toBe('allow')
    expect(profile?.retention_days).toBeNull()
    expect(rest).toStrictEqual([])
  })

  it('reads the model pass only when it is on (8.01.00)', () => {
    const [on, off, junk] = normalizeSourceProfiles({ sources: [
      { id: 'de_reviews', pii: 'redact', pii_llm: true }, { id: 'plain', pii: 'redact', pii_llm: false },
      { id: 'odd', pii: 'redact', pii_llm: 'yes' },
    ] })
    expect(on?.pii_llm).toBe(true)
    expect([off && 'pii_llm' in off, junk && 'pii_llm' in junk]).toStrictEqual([false, false])
  })
})

describe('erasure jobs', () => {
  const job = { job_id: 'er_0123456789ab', status: 'running', field: 'email', value_hash: 'abc', deleted_items: 2 }

  it('normalizes the job list and reads an unknown status as failed', () => {
    const jobs = normalizeErasureJobs({ jobs: [job, { ...job, job_id: 'er_2', status: 'weird' }, { nope: true }] })
    expect(jobs.map((j) => j.status)).toStrictEqual(['running', 'failed'])
    expect(jobs[0]?.deleted_objects).toBe(0)
  })

  it('reads a 202 envelope, and null when it carries no job', () => {
    expect(normalizeErasureJob({ job })?.job_id).toBe('er_0123456789ab')
    expect(normalizeErasureJob({})).toBeNull()
  })

  it('treats queued and running as live', () => {
    expect(isLiveErasure({ status: 'queued' })).toBe(true)
    expect(isLiveErasure({ status: 'completed' })).toBe(false)
  })
  it('reads a whole-source job with its phase, and an unknown phase as absent', () => {
    const [whole, odd] = normalizeErasureJobs({ jobs: [
      { ...job, field: 'source', source: 'web_x', phase: 'raw' },
      { ...job, job_id: 'er_2', field: 'source', phase: 'later' },
    ] })
    expect([whole?.field, whole?.phase]).toStrictEqual(['source', 'raw'])
    expect(odd?.phase).toBeUndefined()
  })

  it('reads the boards phase and its de-identified count, absent reading as 0', () => {
    const [byEmail, before] = normalizeErasureJobs({ jobs: [
      { ...job, phase: 'boards', board_items_deidentified: 4 },
      { ...job, job_id: 'er_2', board_items_deidentified: 'many' },
    ] })
    expect([byEmail?.phase, byEmail?.board_items_deidentified]).toStrictEqual(['boards', 4])
    expect(before?.board_items_deidentified).toBe(0)
  })

  it('reads how many deleted items were a workspace\'s, absent or malformed reading as 0', () => {
    const [reached, before, odd] = normalizeErasureJobs({ jobs: [
      { ...job, deleted_items: 3, deleted_workspace_items: 2 },
      { ...job, job_id: 'er_2' },
      { ...job, job_id: 'er_3', deleted_workspace_items: 'two' },
    ] })
    expect([reached?.deleted_items, reached?.deleted_workspace_items]).toStrictEqual([3, 2])
    expect([before?.deleted_workspace_items, odd?.deleted_workspace_items]).toStrictEqual([0, 0])
  })

  it('reads both review lists with their more flag, the outcome flags and owed lineage (3g-ui)', () => {
    // The outcome flags, each well formed, read as they are.
    const OUTCOME_FLAGS = {
      participants_walked: true, participants_complete: false, participants_erased: 2, participant_guards_malformed: 1,
      deployment_projects_walked: false, agent_memory_walked: true, agent_memory_complete: true,
      review_registries: 'not_backfilled', lineage_owed: true, incomplete_reason: 'run the backfill',
      lineage_owed_replayed: true, lineage_owed_reason: 'not_backfilled', lineage_owed_mode: 'erase',
    } as const
    const [full, odd] = normalizeErasureJobs({ jobs: [
      { ...job, status: 'completed',
        files_needing_review: { count: 2, keys: ['a.csv', 3], more: true },
        files_not_checked: { count: 1, keys: ['projects/p/product_docs/i/'] },
        ...OUTCOME_FLAGS },
      { ...job, job_id: 'er_2', files_not_checked: 'junk', participants_complete: 'yes', review_registries: 'maybe',
        lineage_owed: 1, lineage_owed_reason: 'later', lineage_owed_mode: 'other' },
    ] })
    expect(full).toMatchObject({
      files_needing_review: { count: 2, keys: ['a.csv'], more: true },
      files_not_checked: { count: 1, keys: ['projects/p/product_docs/i/'], more: false },
      ...OUTCOME_FLAGS,
    })
    expect([odd?.files_not_checked, odd?.participants_complete, odd?.review_registries, odd?.lineage_owed,
      odd?.lineage_owed_reason, odd?.lineage_owed_mode]).toStrictEqual([undefined, undefined, undefined, undefined,
      undefined, undefined])
    expect(odd?.participants_erased).toBe(0)
  })

  it('keeps only valid source ids in the erasable list', () => {
    expect(normalizeErasableSources({ jobs: [], sources: ['web_x', 'Bad Id', 7, 'manual_import'] }))
      .toStrictEqual(['web_x', 'manual_import'])
    expect(normalizeErasableSources({ jobs: [] })).toStrictEqual([])
  })

  it("reads a person's erasure sources on their own, valid ids only, none when absent (7.613.00)", () => {
    expect([
      normalizeErasureList({ jobs: [], sources: [], person_sources: ['web_x', 'Bad Id', 7, 'manual_import'] }).personSources,
      normalizeErasureList({ jobs: [], sources: ['web_x'] }).personSources,
    ]).toStrictEqual([['web_x', 'manual_import'], []])
  })

  it('reads jobs and sources from one envelope, each half falling back on its own', () => {
    expect(normalizeErasureList({ jobs: [job], sources: ['web_x'] })).toMatchObject({ jobs: [{ job_id: job.job_id }], sources: ['web_x'] })
    expect(normalizeErasureList({ jobs: 'junk', sources: ['web_x'] })).toStrictEqual({ jobs: [], sources: ['web_x'], sourcesUnread: false, personSources: [], nextCursor: null })
  })

  const live = normalizeErasureJobs({ jobs: [job] })
  const done = normalizeErasureJobs({ jobs: [{ ...job, status: 'completed' }] })
  const failed = normalizeErasureJobs({ jobs: [{ ...job, status: 'failed' }] })

  it('sees an erasure end when a job it saw live has completed or failed', () => {
    expect([live, done, failed].map((jobs) => jobs.length)).toStrictEqual([1, 1, 1])
    expect(erasureEnded(live, done)).toBe(true)
    expect(erasureEnded(live, failed)).toBe(true)
  })

  it('sees no end while the job runs or when it finished before it was first seen', () => {
    expect(erasureEnded(live, live)).toBe(false)
    expect(erasureEnded([], done)).toBe(false)
    expect(erasureEnded(done, done)).toBe(false)
  })
})
