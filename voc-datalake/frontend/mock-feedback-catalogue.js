// Dev-mock route for the Data Explorer's Fields panel, in the wire shape of
// lambda/api/metrics_handler.py `GET /feedback/catalogue` (lambda/shared/feedback_catalogue.py,
// docs/data-catalogue.md):
//
//   GET /feedback/catalogue   {version, table, steps: [{name, meaning}], policy_effects: [{name, meaning}],
//                              fields: [{name, type, meaning, set_by, always_present, key, pii, under_redact,
//                                        under_summary_only, values?, builtin_dimensions?, sub_fields?}]}
//   GET /feedback/catalogue?dataset=projects|documents|personas|aggregates|settings|jobs|audit   the same shape for
//                              a project's META, document and persona rows, and voc-aggregates' Gold METRIC rows and
//                              its configuration, job and audit rows (lambda/shared/data_catalogue.py, 8.00.00); any
//                              other dataset is a 400.
//
// The real catalogues, written by `python -m shared.feedback_catalogue` and `python -m shared.data_catalogue` (with
// docs/data-catalogue.md) and pinned by lambda/shared/test/test_feedback_catalogue.py and test_data_catalogues.py, so
// the mock never drifts from what the API answers. One malformed row (no name) is appended to the feedback
// catalogue so the SPA's lenient schema keeps dropping it in dev.
import { readFileSync } from 'node:fs';

const CATALOGUE = JSON.parse(readFileSync(new URL('./mock-feedback-catalogue.json', import.meta.url), 'utf8'));
const DATASETS = JSON.parse(readFileSync(new URL('./mock-data-catalogues.json', import.meta.url), 'utf8'));
const MALFORMED_ROW = { type: 'string', meaning: 'A malformed row the SPA drops' };
// The server's order (lambda/shared/data_catalogue.py DATASETS), as its 400 names them.
const DATASET_NAMES = ['feedback', 'projects', 'documents', 'personas', 'aggregates', 'settings', 'jobs', 'audit'];

function datasetCatalogue(dataset) {
  if (dataset === null || dataset === 'feedback') return { ...CATALOGUE, fields: [...CATALOGUE.fields, MALFORMED_ROW] };
  return Object.hasOwn(DATASETS, dataset) ? DATASETS[dataset] : null;
}

export function handleFeedbackCatalogueRoutes(req, res, url, send) {
  if (url.pathname !== '/feedback/catalogue') return false;
  if (req.method !== 'GET') {
    send(405, { success: false, error: 'Method not allowed' });
    return true;
  }
  const catalogue = datasetCatalogue(url.searchParams.get('dataset'));
  if (catalogue === null) send(400, { success: false, error: `dataset must be one of: ${DATASET_NAMES.join(', ')}` });
  else send(200, catalogue);
  return true;
}
