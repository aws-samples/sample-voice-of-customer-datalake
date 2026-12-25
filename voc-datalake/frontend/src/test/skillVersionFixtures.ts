/**
 * @fileoverview A skill version as Agents → Skills reads it (`GET …/skills/<role>/versions/<n>`): the review fields of
 * one a person proposed on the shared v1, not yet decided, for the specs to complete with its number, summary, record
 * and diff.
 */

/** When the fixture version was proposed. */
export const PROPOSED_AT = '2026-11-10T09:00:00Z'

/** A version a person (admin-sub) proposed on the shared v1, with its reason, no benchmark and no event yet. */
export const PERSON_PROPOSAL = {
  status: 'proposed' as const, why: { run_id: '', failure: '', comment: 'Stricter.' },
  proposed_by: 'admin-sub', proposed_by_kind: 'person', proposed_at: PROPOSED_AT,
  accepted_by: '', accepted_at: '', rejected_by: '', rejected_at: '', restores: 0,
  base: { shared: true, version: 1 }, benchmark: { claimed: null, measured: null }, expected_case: '', events: [],
  made_with: null,
}
