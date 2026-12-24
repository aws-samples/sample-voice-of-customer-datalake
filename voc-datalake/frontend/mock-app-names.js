// App-review connector names (POST /integrations/{source}/apps), as the API answers them: the source an iOS or
// Android connector's reviews are stored under (the API's app_source_platform, 7.232.00), and the save's
// 400 for a name its reviews could never be imported under (lambda/api/integrations_handler.py
// _check_app_review_name). The key is `<app_name>_iOS` / `<app_name>_Android`, the name trimmed, then cleaned as the
// ingest schema stores it (lambda/shared/ingest_schemas.py stored_source_platform: at most 256 characters, control
// characters dropped, NFKC, invisible characters dropped, no '#', not blank). Used by mock-server.js;
// scripts/mock-app-names.test.mjs pins it. One difference stays: the mock answers "app_name is required" for a name
// that is not text, where the API answers this refusal; and the Unicode tables (Cc / Cf, NFKC) are Node's, not
// Python's, so a code point newer than one of them may be read differently. The rule is the API's from 7.232.00.

/** The suffix each app-review plugin puts after the app's name (the API's APP_REVIEW_SUFFIXES). */
export const APP_REVIEW_SUFFIXES = Object.freeze({ app_reviews_ios: '_iOS', app_reviews_android: '_Android' });
/** ingest_schemas.py MAX_SOURCE_PLATFORM_LENGTH. */
export const MAX_SOURCE_PLATFORM_LENGTH = 256;

// ingest_schemas.py _CONTROL_CHARS (sanitize_string's strip), then the Cc / Cf categories _normalized_source_platform drops.
const CONTROL_CHARS = /[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/g;
const INVISIBLE_CHARS = /[\p{Cc}\p{Cf}]/gu;
const KEY_SEPARATOR = '#';

/** Python's len(): code points, not UTF-16 units. */
const length = (text) => [...text].length;

// Python's str.strip(): its whitespace (str.isspace), which is not JavaScript's trim() set (Python strips
// \x1c-\x1f and \x85 and keeps \uFEFF).
const PY_SPACE = '[\\t\\n\\v\\f\\r\\x1c-\\x20\\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000]';
const PY_STRIP = new RegExp(`^${PY_SPACE}+|${PY_SPACE}+$`, 'gu');
/** Python's str.strip(). */
export const pyStrip = (text) => text.replace(PY_STRIP, '');

/** The source_platform an ingest message stores for `value`, or null when the message would be refused. */
export function storedSourcePlatform(value) {
  if (length(value) > MAX_SOURCE_PLATFORM_LENGTH) return null;
  const visible = pyStrip(pyStrip(value.replace(CONTROL_CHARS, '')).normalize('NFKC').replace(INVISIBLE_CHARS, ''));
  if (visible === '' || visible.includes(KEY_SEPARATOR) || length(visible) > MAX_SOURCE_PLATFORM_LENGTH) return null;
  return visible;
}

/** The source an app-review connector's reviews are stored under, or null (no name, another connector, a name the
 * ingest refuses, or one of invisible characters only, which would store as a bare suffix). */
export function appSourcePlatform(source, app) {
  const suffix = APP_REVIEW_SUFFIXES[source];
  const name = app?.app_name;
  if (suffix === undefined || typeof name !== 'string') return null;
  const trimmed = pyStrip(name);
  if (trimmed === '') return null;
  return storedSourcePlatform(trimmed) === null ? null : storedSourcePlatform(`${trimmed}${suffix}`);
}

/** The save's 400 message for an app-review connector whose reviews could never be imported, else null. */
export function appReviewNameError(source, app) {
  const suffix = APP_REVIEW_SUFFIXES[source];
  if (suffix === undefined || appSourcePlatform(source, app) !== null) return null;
  return 'Reviews cannot be imported under that app_name: use visible text with no "#", at most '
    + `${MAX_SOURCE_PLATFORM_LENGTH - suffix.length} characters once normalised.`;
}
