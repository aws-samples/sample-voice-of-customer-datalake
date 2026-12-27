// Dev-mock route for a document's lineage (8.00.00, docs/project-workspace.md → Lineage), in the wire shape of
// lambda/shared/document_lineage_routes.py (lambda/shared/document_lineage.py):
//
//   GET /projects/{id}/documents/{doc}/lineage[?ids=a,b]
//     -> {document_id, document_type, sentences: [{index, text, feedback_ids}], sentences_truncated, cited_ids,
//         evidence_count, traced_by: citations|evidence, reviews: [{feedback_id, status: 'resolved', source_platform,
//         source_channel, source_created_at, processed_at, category, subcategory, sentiment_label, pii_policy, …,
//         raw: {archived, current, versions: [{key, last_modified}], truncated}, silver: {versions, truncated}}
//         | {feedback_id, status: 'unavailable'}], pending_ids, pending_count}
//     404 `Project not found` / `Document not found`; 400 for `ids` naming more than 25 reviews or one the document
//     neither cites nor was written from.
//
// It reads the mock's live state, so it follows it for the process lifetime: a document saved meanwhile (a focus
// group's `[fb:<id>]` citations) is traced by its sentences, a seeded PR/FAQ or PRD (no inline citation) by the reviews
// it was written from, and a review the caller's category scope hides (mock-scope.js), or one the fixtures do not
// hold (`fb_erased`), answers `unavailable`, one shape for all. The keys are made up the way the lake names them
// (shared/raw_versions.py, shared/silver_provenance.py): one Bronze version per review, none for a `redact` source,
// and one Silver version for a review corrected by hand. No object is read, as on the server.
// Wired into mock-server.js by handleDomainModules.
import { createHash } from 'node:crypto';
import { scopeAdmits } from './mock-scope.js';

const ROUTE = /^\/projects\/([^/]+)\/documents\/([^/]+)\/lineage$/;
// shared/focus_group_documents.py CITATION; LEADING_CITATIONS: the citations a chunk starts with.
const CITATION_SOURCE = String.raw`\[fb:([A-Za-z0-9_-]{1,128})\]`;
const CITATION = new RegExp(CITATION_SOURCE, 'g');
const LEADING_CITATIONS = new RegExp(String.raw`^(?:\s*${CITATION_SOURCE})+`);
const MAX_RESOLVED = 25;
const MAX_SENTENCES = 300;
const MAX_SENTENCE_CHARS = 600;
const MAX_PENDING = 500;
const MAX_ID_CHARS = 128;
const SUMMARY_FIELDS = ['source_platform', 'source_channel', 'source_created_at', 'processed_at', 'category',
  'subcategory', 'sentiment_label', 'pii_policy', 'pipeline_version', 'enrichment_mode', 'updated_at', 'change_reason'];

const bad = (status, error) => [status, { success: false, error }];
const citationsOf = (text) => [...new Set([...text.matchAll(CITATION)].map((match) => match[1]))];
const isCitationsOnly = (sentence) => sentence.replace(CITATION, '').trim() === '';

/** One line's sentences, each with the citations right after it (document_lineage._line_sentences). */
function lineSentences(line) {
  const out = [];
  for (let chunk of line.split(/(?<=[.!?])\s+/)) {
    const lead = LEADING_CITATIONS.exec(chunk);
    if (lead && out.length > 0) {
      out[out.length - 1] = `${out.at(-1)} ${lead[0].trim()}`;
      chunk = chunk.slice(lead[0].length);
    }
    if (chunk.trim() !== '') out.push(chunk.trim());
  }
  return out;
}

function sentencesOf(content) {
  const out = [];
  for (const line of content.split(/\r?\n/)) {
    for (const sentence of lineSentences(line)) {
      if (out.length > 0 && isCitationsOnly(sentence)) out[out.length - 1] = `${out.at(-1)} ${sentence}`;
      else out.push(sentence);
    }
  }
  return out;
}

/** The link `[label](target)` starting at `open` (a `[`): `[label, end]`, or null when none starts there. The label
 *  runs to the first `]` and the target to the first `)`, as `\[([^\]]*)\]\([^)]*\)` reads them, found by `indexOf`
 *  (no backtracking regular expression). */
function linkAt(text, open) {
  const close = text.indexOf(']', open + 1);
  if (close === -1 || text[close + 1] !== '(') return null;
  const end = text.indexOf(')', close + 2);
  return end === -1 ? null : [text.slice(open + 1, close), end + 1];
}

/** `text` with every `[label](target)` replaced by its label, scanned left to right in one pass. */
function unwrapLinks(text) {
  const parts = [];
  const cursor = { at: 0, from: 0 };
  while (cursor.at < text.length) {
    const open = text.indexOf('[', cursor.at);
    if (open === -1) break;
    const link = linkAt(text, open);
    if (link === null) { cursor.at = open + 1; continue; }
    parts.push(text.slice(cursor.from, open), link[0]);
    cursor.at = link[1];
    cursor.from = link[1];
  }
  parts.push(text.slice(cursor.from));
  return parts.join('');
}

/** The words a reader sees (document_series.plain_text, roughly: block markers, links and emphasis go). */
function plainText(text) {
  return unwrapLinks(text
    .replace(/!\[([^\]]*)\]\([^)]*\)/g, '$1'))
    .replace(/^\s{0,3}(?:#{1,6}\s+|>\s?)/, ' ')
    .replace(/^\s*(?:[-*+]|\d{1,9}[.)])\s+/, ' ')
    .replace(/\*\*|__|~~|`/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

function citedSentences(content) {
  if (typeof content !== 'string') return [[], false];
  const cited = [];
  for (const [index, sentence] of sentencesOf(content).entries()) {
    const ids = citationsOf(sentence);
    if (ids.length === 0) continue;
    if (cited.length >= MAX_SENTENCES) return [cited, true];
    cited.push({ index, text: plainText(sentence.replace(CITATION, ' ')).slice(0, MAX_SENTENCE_CHARS), feedback_ids: ids });
  }
  return [cited, false];
}

const sha = (text, length) => createHash('sha256').update(text).digest('hex').slice(0, length);

/** The made-up Bronze key of a review: `raw/{source}/{yyyy}/{mm}/{dd}/{id}/{sha16}.json`. */
function rawKey(row) {
  const day = String(row.source_created_at ?? '2026-01-01').slice(0, 10).replaceAll('-', '/');
  return `raw/${row.source_platform}/${day}/${row.feedback_id}/${sha(row.original_text ?? row.feedback_id, 16)}.json`;
}

function resolved(row) {
  const summary = Object.fromEntries(SUMMARY_FIELDS.filter((name) => typeof row[name] === 'string').map((name) => [name, row[name]]));
  const archived = row.pii_policy !== 'redact';
  const current = archived ? rawKey(row) : null;
  const edited = row.category_source === 'manual' || typeof row.updated_at === 'string';
  const silver = edited
    ? [{ key: `silver/${row.source_platform}/${row.feedback_id}/20260101T000000000000Z-${sha(row.feedback_id, 8)}.json`,
      last_modified: row.updated_at ?? null }]
    : [];
  return {
    feedback_id: row.feedback_id, status: 'resolved', ...summary,
    raw: { archived, current, versions: archived ? [{ key: current, last_modified: row.processed_at ?? null }] : [], truncated: false },
    silver: { versions: silver, truncated: false },
  };
}

function review(shared, feedbackId) {
  const row = shared.mockFeedback.find((item) => item.feedback_id === feedbackId);
  return row && scopeAdmits(row.category) ? resolved(row) : { feedback_id: feedbackId, status: 'unavailable' };
}

/** The `ids` query: null when absent or blank, else its ids (a 400 message when it names too many or a stranger). */
function requestedIds(raw, allowed) {
  if (raw === null || raw.trim() === '') return { ids: null };
  const ids = [...new Set(raw.split(',').map((part) => part.trim()).filter((part) => part !== ''))];
  if (ids.length > MAX_RESOLVED) return { error: `ids may name at most ${MAX_RESOLVED} reviews` };
  if (ids.some((id) => !allowed.includes(id))) return { error: 'ids must name reviews this document cites or was written from' };
  return { ids };
}

function lineage(shared, doc, idsQuery) {
  const [sentences, truncated] = citedSentences(doc.content);
  const cited = [...new Set(sentences.flatMap((sentence) => sentence.feedback_ids))];
  const evidence = [...new Set((Array.isArray(doc.input_feedback_ids) ? doc.input_feedback_ids : [])
    .filter((id) => typeof id === 'string' && id.length > 0 && id.length <= MAX_ID_CHARS))];
  const asked = requestedIds(idsQuery, [...cited, ...evidence]);
  if (asked.error) return bad(400, asked.error);
  const wanted = asked.ids ?? (cited.length > 0 ? cited : evidence);
  const pending = wanted.slice(MAX_RESOLVED);
  return [200, {
    document_id: doc.document_id, document_type: doc.document_type, sentences, sentences_truncated: truncated,
    cited_ids: cited, evidence_count: evidence.length, traced_by: cited.length > 0 ? 'citations' : 'evidence',
    reviews: wanted.slice(0, MAX_RESOLVED).map((id) => review(shared, id)),
    pending_ids: pending.slice(0, MAX_PENDING), pending_count: pending.length,
  }];
}

/** Handle this module's route; returns true when the request was taken. */
export function handleDocumentLineageRoutes(req, res, url, send, shared) {
  const match = url.pathname.match(ROUTE);
  if (!match) return false;
  if (req.method !== 'GET') {
    send(405, { success: false, error: 'Method not allowed' });
    return true;
  }
  const detail = shared.mockProjectDetails[decodeURIComponent(match[1])];
  const doc = detail?.documents?.find((row) => row.document_id === decodeURIComponent(match[2]));
  if (!detail) send(...bad(404, 'Project not found'));
  else if (!doc) send(...bad(404, 'Document not found'));
  else send(...lineage(shared, doc, url.searchParams.get('ids')));
  return true;
}
