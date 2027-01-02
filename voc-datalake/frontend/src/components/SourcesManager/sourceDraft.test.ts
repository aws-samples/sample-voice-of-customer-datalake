/** knownSourceIds: the source ids reviews really carry (docs/source-policies.md). */
import { describe, expect, it } from 'vitest'
import { knownSourceIds, newIdProblem, newProfile, newProfileId } from './sourceDraft'

describe('knownSourceIds', () => {
  it('lists plugins, the platform sources and each scraper name\'s key, never the webscraper plugin id', () => {
    expect(knownSourceIds(['webscraper', 'github_issues'], ['trustpilot_reviews', 'Shop Reviews', 'www.example.com', '!!!']))
      .toStrictEqual(['github_issues', 'trustpilot_reviews', 'shop_reviews', 'www_example_com', 'feedback_form', 'manual_import'])
  })

  it('works without scrapers', () => {
    expect(knownSourceIds(['webscraper'])).toStrictEqual(['feedback_form', 'manual_import'])
  })
})

describe('newProfileId', () => {
  it('saves a scraper name under its key and an id in the format as it is (8.00.00)', () => {
    expect([newProfileId('Shop Reviews'), newProfileId('support_tickets'), newProfileId('!!!')])
      .toStrictEqual(['shop_reviews', 'support_tickets', '!!!'])
  })
})

describe('newIdProblem', () => {
  it('refuses csv_upload as a new id: its folder holds whole-file uploads', () => {
    expect(newIdProblem('csv_upload', [])).toBe('components:sourcesManager.problems.idReserved')
  })

  it('refuses json_upload as a new id', () => {
    expect(newIdProblem('json_upload', [])).toBe('components:sourcesManager.problems.idReserved')
  })

  it('refuses asks as a new id: an erasure files its records of the asks under it', () => {
    expect(newIdProblem('asks', [])).toBe('components:sourcesManager.problems.idReservedRecords')
  })

  it('still names a reserved id already in the list as a duplicate', () => {
    expect(newIdProblem('csv_upload', [newProfile('csv_upload')])).toBe('components:sourcesManager.problems.idDuplicate')
  })

  it('accepts the paste and form sources', () => {
    expect([newIdProblem('manual_import', []), newIdProblem('feedback_form', [])]).toStrictEqual([null, null])
  })

  // 7.338.00's follow-up: every source the erasure, retention and delete jobs file their records under, as the API.
  const JOB_RECORD_SOURCES = ['participant', 'memory', 'agent_memory_person', 'workspace_projects',
    'deployment_projects', 'workspace_members', 'prioritization', 'unknown']

  it('refuses each source a job files its records under as a new id, as the API does', () => {
    expect(JOB_RECORD_SOURCES.map((id) => newIdProblem(id, [])))
      .toStrictEqual(JOB_RECORD_SOURCES.map(() => 'components:sourcesManager.problems.idReservedRecords'))
  })

  it('accepts the boards\' own source: an admin saves its profile to opt in to their raw copies', () => {
    expect(newIdProblem('feature_requests', [])).toBeNull()
  })
})
