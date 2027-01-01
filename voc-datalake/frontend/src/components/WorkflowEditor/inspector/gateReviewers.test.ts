/**
 * A gate's reviewers: a row that names no advisory takes its default's, and a name that is only an inherited property
 * of a plain object (`constructor`, `toString`) is no default reviewer (frontend-12).
 */
import { describe, expect, it } from 'vitest'
import { isDefaultReviewer, reviewersOf, stored } from './gateReviewers'

describe('a reviewer named like an object property', () => {
  it('reads as blocking, not as the property, and is stored without an advisory', () => {
    const [reviewer] = reviewersOf({ reviewers: [{ name: 'constructor', focus: 'x' }] })
    expect([reviewer, reviewer === undefined ? null : stored(reviewer)]).toStrictEqual([
      { name: 'constructor', advisory: false, focus: 'x' }, { name: 'constructor', focus: 'x' },
    ])
  })

  it('is not a default reviewer, so it needs a focus of its own', () => {
    expect(['constructor', 'toString', 'first-principles'].map(isDefaultReviewer)).toStrictEqual([false, false, true])
  })
})

describe('a default reviewer', () => {
  it('takes its default advisory when its row names none', () => {
    expect(reviewersOf({ reviewers: [{ name: 'first-principles' }, { name: 'security' }] })).toStrictEqual([
      { name: 'first-principles', advisory: true }, { name: 'security', advisory: false },
    ])
  })
})
