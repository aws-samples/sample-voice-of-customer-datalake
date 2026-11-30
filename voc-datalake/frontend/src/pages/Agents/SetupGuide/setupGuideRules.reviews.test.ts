/**
 * @fileoverview The setup guide's two review steps found done (7.182.00): Understand the repository is done once any
 * connection has an approved knowledge pack, Tenets once any connection has an accepted tenets version
 * (`GuideFacts.reviews`, read from the knowledge and tenets overviews). Until they are read (null) they stay a review
 * step, never a false "done"; and both are counted, so a deployment with everything set up reads 6 of 6.
 */
import { describe, expect, it } from 'vitest'
import { MAX_REVIEW_READS, progressCount, reviewOutcome, stepStatus, stepStatuses } from './setupGuideRules'
import type { SetupProgress, SetupStepId, StepChoice } from '../../../api/engineeringSetupApi'
import type { GuideFacts, StepStatuses } from './setupGuideRules'

const pending = (): Pick<SetupProgress, 'steps'> => {
  const steps: Record<SetupStepId, StepChoice> = {
    prerequisites: 'pending', understand: 'pending', tenets: 'pending', triage: 'pending', bug_fixer: 'pending',
    feature_builder: 'pending', ready: 'pending',
  }
  return { steps }
}

const facts = (reviews?: GuideFacts['reviews']): GuideFacts =>
  ({ agents: [], connections: [], apps: 0, issues: null, readiness: {}, ...(reviews === undefined ? {} : { reviews }) })

describe('the review steps', () => {
  it('are done once a pack is approved and a tenets version accepted', () => {
    const read = facts({ understand: true, tenets: true })
    expect([stepStatus('understand', read, pending()), stepStatus('tenets', read, pending())]).toStrictEqual(['done', 'done'])
  })

  it('stay review steps while nothing is approved', () => {
    const read = facts({ understand: false, tenets: false })
    expect([stepStatus('understand', read, pending()), stepStatus('tenets', read, pending())]).toStrictEqual(['review', 'review'])
  })

  it('stay review steps while their reads are pending', () => {
    for (const read of [facts(), facts({ understand: null, tenets: null })]) {
      expect([stepStatus('understand', read, pending()), stepStatus('tenets', read, pending())]).toStrictEqual(['review', 'review'])
    }
  })

  it('are each found on their own', () => {
    const read = facts({ understand: true, tenets: false })
    expect([stepStatus('understand', read, pending()), stepStatus('tenets', read, pending())]).toStrictEqual(['done', 'review'])
  })
})

describe('the count', () => {
  const statuses = (overrides: Partial<StepStatuses>): StepStatuses => ({ ...stepStatuses(facts(), pending()), ...overrides })

  it('counts the review steps: six steps, every one but the last', () => {
    expect(progressCount(statuses({}))).toStrictEqual({ done: 0, total: 6 })
  })

  it('counts a review step once it is done', () => {
    expect(progressCount(statuses({ prerequisites: 'done', understand: 'done', tenets: 'done' })))
      .toStrictEqual({ done: 3, total: 6 })
  })
})

describe('a review step\'s outcome from its reads', () => {
  it('is done once one connection says so, whatever the others', () => {
    expect([reviewOutcome(true, 1, false), reviewOutcome(true, MAX_REVIEW_READS + 5, false)]).toStrictEqual([true, true])
  })

  it('is not done only once every connection was read and answered no', () => {
    expect([reviewOutcome(false, 3, true), reviewOutcome(false, 0, true)]).toStrictEqual([false, false])
  })

  it('is not known while a read is pending or failed, or before the connections are read', () => {
    expect([reviewOutcome(false, 3, false), reviewOutcome(false, undefined, true)]).toStrictEqual([null, null])
  })

  it('is not known past the connections it reads, never "not done"', () => {
    expect([reviewOutcome(false, MAX_REVIEW_READS, true), reviewOutcome(false, MAX_REVIEW_READS + 1, true)])
      .toStrictEqual([false, null])
  })
})
