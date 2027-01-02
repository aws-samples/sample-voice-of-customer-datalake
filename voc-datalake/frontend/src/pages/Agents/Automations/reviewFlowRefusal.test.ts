/**
 * @fileoverview (8.00.00) The Agents API's refusal of an automation on a flow that reviews a pull request is told by its
 * code alone (`review_flow_needs_a_person`), never its sentence.
 */
import { describe, it, expect } from 'vitest'
import { ApiError } from '../../../lib/errors'
import { isReviewFlowRefusal } from './reviewFlowRefusal'

describe('isReviewFlowRefusal', () => {
  it('reads the refusal by its code, at a save or an Enable', () => {
    expect([
      isReviewFlowRefusal(new ApiError(400, 'refused', 'review_flow_needs_a_person')),
      isReviewFlowRefusal(new ApiError(409, 'refused', 'review_flow_needs_a_person')),
      isReviewFlowRefusal(new ApiError(409, 'this flow reviews a pull request', 'token_expired')),
      isReviewFlowRefusal(new ApiError(400, 'this flow reviews a pull request')),
      isReviewFlowRefusal(new Error('review_flow_needs_a_person')),
    ]).toStrictEqual([true, true, false, false, false])
  })
})
