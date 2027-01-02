/**
 * @fileoverview (8.00.00) The Agents API's refusal of an engineering automation on a flow that reviews a pull request
 * (api/agents_handler.py `_refuse_review_flow`: a save 400, an Enable 409, code `review_flow_needs_a_person`): only an
 * administrator starts such a flow, with Start a run and the pull request's number. The automation's set-up drawer,
 * its Enable and its Flow tab's Run another flow say so in the app's words (`automations.reviewFlow`).
 *
 * @module pages/Agents/Automations/reviewFlowRefusal
 */
import { apiErrorCode } from '../../../lib/errors'

/** The refusal's code, as shared/engineering_agent_runs.py `REVIEW_FLOW_CODE` names it. */
const REVIEW_FLOW_CODE = 'review_flow_needs_a_person'

/** Whether `error` is that refusal. */
export function isReviewFlowRefusal(error: unknown): boolean {
  return apiErrorCode(error) === REVIEW_FLOW_CODE
}
