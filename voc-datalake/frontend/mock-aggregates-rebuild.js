// Replay limits mock (8.00.00, G135), in lambda/shared/aggregates_rebuild_routes.py's wire shape:
//   GET  /settings/categories/reprocess/{job_id}/changes -> {job_id, items, total, kept_limit, truncated}
//        (404 {success: false, error} for an id that is no reprocess job of the mock)
//   POST /settings/aggregates/rebuild {date_from, date_to} -> 202 {job}; 400 for a range that is not a bounded past
//        one (at most 92 days, none after today, no other field); 409 while a rebuild or a reprocess job runs
//   GET  /settings/aggregates/rebuild -> {job | null, last_check | null}
// A started rebuild advances one day per read until it completes, as the worker's checkpoints would show it. The
// daily check is seeded with one mismatch, so the panel shows a repair. Stateful for the life of the process; the
// mock caller is an admin, so the real routes' 403 is not reproduced. Wired into mock-server.js by
// handleDomainModules, which hands it the reprocess jobs (`shared.mockReprocessJobs`).

const REBUILD = '/settings/aggregates/rebuild';
const CHANGES = /^\/settings\/categories\/reprocess\/([^/]+)\/changes$/;
const MAX_RANGE_DAYS = 92;
const DAY_MS = 24 * 60 * 60 * 1000;
const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;

const rebuilds = [];
const yesterday = new Date(Date.now() - DAY_MS).toISOString().slice(0, 10);
const lastCheck = {
  day: yesterday, checked_at: `${yesterday}T04:20:00+00:00`, status: 'mismatch', items: 42, rows_checked: 118,
  mismatched_rows: 1,
  mismatches: [{ pk: 'METRIC#daily_category#delivery', day: yesterday, field: 'count', stored: 13, expected: 12 }],
  repair: `Rebuild the counters of ${yesterday}: Administration (Taxonomy, Rebuild the counters) for this scope, or `
    + `scripts/retention/rebuild_aggregates.py --from ${yesterday} --to ${yesterday} --apply.`,
};

const dayNumber = (value) => {
  if (typeof value !== 'string' || !ISO_DAY.test(value)) return null;
  const parsed = Date.parse(`${value}T00:00:00Z`);
  return Number.isNaN(parsed) || new Date(parsed).toISOString().slice(0, 10) !== value ? null : parsed / DAY_MS;
};

function rangeError(body) {
  if (!body || typeof body !== 'object' || Array.isArray(body)) return 'Request body must be a JSON object';
  const unknown = Object.keys(body).filter((key) => key !== 'date_from' && key !== 'date_to');
  if (unknown.length > 0) return `Unknown field: ${unknown[0]}`;
  const first = dayNumber(body.date_from);
  const last = dayNumber(body.date_to);
  if (first === null) return 'date_from must be a date (YYYY-MM-DD)';
  if (last === null) return 'date_to must be a date (YYYY-MM-DD)';
  if (first > last) return 'date_from must not be after date_to';
  if (last > Math.floor(Date.now() / DAY_MS)) return 'date_to must not be after today';
  if (last - first + 1 > MAX_RANGE_DAYS) return `A rebuild covers at most ${MAX_RANGE_DAYS} days`;
  return null;
}

const live = (job) => job.status === 'queued' || job.status === 'running';

function advance(job) {
  if (job.status === 'queued') job.status = 'running';
  else if (job.status === 'running') {
    job.days_done = Math.min(job.days_total, job.days_done + 1);
    job.items += 12;
    job.rows_written += 3;
    job.rows_unchanged += 9;
    job.current_day = new Date((dayNumber(job.date_from) + job.days_done - 1) * DAY_MS).toISOString().slice(0, 10);
    if (job.days_done === job.days_total) {
      job.status = 'completed';
      job.finished_at = new Date().toISOString();
    }
  }
  return job;
}

function startRebuild(body, shared) {
  const error = rangeError(body);
  if (error) return [400, { success: false, error }];
  if (rebuilds.some(live) || shared.mockReprocessJobs.some(live)) {
    return [409, { success: false, error: 'A rebuild or a reprocess of these counters is already queued or running' }];
  }
  const now = new Date();
  const job = {
    job_id: `ab_${now.getTime().toString(16).padStart(12, '0')}`, status: 'queued', date_from: body.date_from,
    date_to: body.date_to, days_total: dayNumber(body.date_to) - dayNumber(body.date_from) + 1, days_done: 0, items: 0,
    rows_written: 0, rows_unchanged: 0, rows_zeroed: 0, rows_conflicted: 0, days_unsettled: 0, days_too_large: 0,
    days_empty: 0, started_by: shared.mockCaller.username, created_at: now.toISOString(),
  };
  rebuilds.push(job);
  return [202, { job }];
}

/** A reprocess job's comparison: every review it "updated", its category before and after, a text field named. */
function changesOf(job) {
  const total = job.updated ?? 0;
  const items = Array.from({ length: Math.min(total, 5) }, (_, n) => ({
    feedback_id: `fb_mock_${n + 1}`, source_platform: 'webscraper',
    fields: [
      { field: 'category', values_kept: true, before: 'billing', after: 'delivery' },
      { field: 'usefulness', values_kept: true, before: 'low', after: 'medium' },
      ...(job.mode === 'raw' ? [{ field: 'normalized_text', values_kept: false }] : []),
    ],
  }));
  return { job_id: job.job_id, items, total, kept_limit: 200, truncated: total > items.length };
}

export function handleAggregatesRebuildRoutes(req, res, url, send, shared) {
  const changes = url.pathname.match(CHANGES);
  if (changes) {
    if (req.method !== 'GET') { send(405, { success: false, error: 'Method not allowed' }); return true; }
    const job = shared.mockReprocessJobs.find((candidate) => candidate.job_id === changes[1]);
    if (!job) { send(404, { success: false, error: 'Reprocess job not found' }); return true; }
    send(200, changesOf(job));
    return true;
  }
  if (url.pathname !== REBUILD) return false;
  if (req.method === 'GET') {
    const latest = rebuilds.at(-1);
    send(200, { job: latest ? advance(latest) : null, last_check: lastCheck });
    return true;
  }
  if (req.method !== 'POST') { send(405, { success: false, error: 'Method not allowed' }); return true; }
  shared.collectJson(req, res, (body) => {
    const [status, payload] = startRebuild(body, shared);
    send(status, payload);
  });
  return true;
}
