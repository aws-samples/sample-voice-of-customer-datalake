// A form's daily response cap (8.00.00), as lambda/shared/form_submission_cap.py and the forms handler answer it:
//
//   every form record          `daily_limit: {limit, default, highest, raised, set_by?, set_at?}` (signed-in reads only)
//   POST /feedback-forms/{id}/daily-limit   {daily_limit: number | null} → {success, form_id, daily_limit}; a value
//                              that is not a whole number from 10,000 to 100,000 (or null: the default) is 400
//                              `daily_limit_out_of_range`; an imported form 409 `imported_form`. The dev user is an
//                              admin, so the mock never answers the 403 a non-admin gets.
//
// Stateful for the process: the cap is kept on the stored form as the handler keeps it (`daily_response_limit`,
// `…_set_by`, `…_set_at`), which no record shows as such (mock-forms-v2.js STORED_ONLY).

const DEFAULT_DAILY_LIMIT = 10_000;
const HIGHEST_DAILY_LIMIT = 100_000;
const DEV_ADMIN_SUB = 'dev-admin';
/** The stored attributes only the server reads (mock-forms-v2.js leaves them out of every record). */
export const DAILY_LIMIT_STORED = ['daily_response_limit', 'daily_response_limit_set_by', 'daily_response_limit_set_at'];

const inRange = (value) => Number.isInteger(value) && value >= DEFAULT_DAILY_LIMIT && value <= HIGHEST_DAILY_LIMIT;

/** `daily_limit` as a form record carries it (form_submission_cap.py `daily_limit_view`). */
export function dailyLimitView(item) {
  const stored = item.daily_response_limit;
  const limit = inRange(stored) ? stored : DEFAULT_DAILY_LIMIT;
  const raised = limit !== DEFAULT_DAILY_LIMIT;
  return {
    limit, default: DEFAULT_DAILY_LIMIT, highest: HIGHEST_DAILY_LIMIT, raised,
    ...(raised && item.daily_response_limit_set_by ? { set_by: item.daily_response_limit_set_by } : {}),
    ...(raised && item.daily_response_limit_set_at ? { set_at: item.daily_response_limit_set_at } : {}),
  };
}

/** POST …/daily-limit on the stored `item`. */
export function setDailyLimit(item, body) {
  if (item.imported) {
    return [409, { success: false, error: 'An imported form stays off: it has no public link', code: 'imported_form' }];
  }
  const value = body.daily_limit;
  if (!('daily_limit' in body) || (value !== null && !inRange(value))) {
    return [400, { success: false, code: 'daily_limit_out_of_range',
      error: `daily_limit must be a whole number from ${DEFAULT_DAILY_LIMIT} to ${HIGHEST_DAILY_LIMIT}, or null for the default` }];
  }
  const now = new Date().toISOString();
  for (const key of DAILY_LIMIT_STORED) delete item[key];
  if (value !== null) Object.assign(item, { daily_response_limit: value, daily_response_limit_set_by: DEV_ADMIN_SUB, daily_response_limit_set_at: now });
  Object.assign(item, { updated_at: now, updated_by: DEV_ADMIN_SUB });
  return [200, { success: true, form_id: item.form_id, daily_limit: dailyLimitView(item) }];
}
