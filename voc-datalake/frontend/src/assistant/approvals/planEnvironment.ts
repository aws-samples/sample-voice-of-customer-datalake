/**
 * @fileoverview The page context an approved plan's writes run in (8.00.00, docs/assistant-plan-mode.md → Runtime):
 * the window and reply language the plan card was shown with (as every interactive card's job reads them) and the
 * page's date basis, sent as `env` with `POST /agents/plans` and handed by the conductor to each step
 * (`lambda/shared/plan_env.py`). A value the server would refuse is left out, so the step falls back to the
 * runner's default for it instead of the approval failing.
 *
 * @module assistant/approvals/planEnvironment
 */
import type { PlanEnvironment } from '../../api/plansApi'
import type { DateBasis } from '../../api/types'
import type { JobEnvironment } from './shown'

/** The server's bounds (`lambda/shared/plan_env.py`). */
const MAX_DAYS = 9999
const LANGUAGE_TAG = /^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})?$/

const isPlanDays = (days: number): boolean => Number.isInteger(days) && days >= 0 && days <= MAX_DAYS

/** The plan's `env` from the card's job environment and the page's date basis. */
export function planEnvironment(job: JobEnvironment, dateBasis: DateBasis): PlanEnvironment {
  return {
    ...(isPlanDays(job.days) ? { days: job.days } : {}),
    ...(LANGUAGE_TAG.test(job.responseLanguage) ? { response_language: job.responseLanguage } : {}),
    date_basis: dateBasis,
  }
}
