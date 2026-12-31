/**
 * @fileoverview The daily email limits' checks (DailyCapFields, ParticipantSettingsCard; shared/participants_settings.py
 * `validate_changes`): a limit is a whole number from 1 to its maximum, and the API's 400 naming one is its refusal.
 * @module pages/Settings/dailyCaps
 */
import { apiErrorStatus } from '../../api/apiErrorStatus'
import { MAX_DAILY_SEND_CAP } from '../../api/participantsSchema'
import { serverReason } from '../../lib/errors'

const BAD_REQUEST = 400

/** Whether `value` is a whole number from 1 to `max`. */
export function isValidCap(value: number, max: number = MAX_DAILY_SEND_CAP): boolean {
  return Number.isInteger(value) && value >= 1 && value <= max
}

/** Whether `error` is the API's 400 for a limit (a workspace's above the deployment's maximum, or out of range). */
export function isCapRefusal(error: unknown): boolean {
  if (apiErrorStatus(error) !== BAD_REQUEST) return false
  return /\b(daily_send_cap|workspace_daily_max)\b/u.test(serverReason(error) ?? '')
}
