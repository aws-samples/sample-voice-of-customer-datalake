/**
 * A source's name in the source id format: the key a source profile, the restricted-source rule and an access list's
 * grants match on (8.00.00). The stream's copy of `lambda/shared/source_keys.py`, pinned to it by
 * `schemas/source-key-cases.json`; the web app imports this one (`@stream/tools/source-key`), so it stays browser-safe
 * (no imports).
 *
 * A name already in the id format is its own key. Otherwise: decomposed (NFKD), its combining accents (U+0300 to
 * U+036F) dropped, lower-cased, every run of characters outside a-z, 0-9, `_` and `-` replaced by one `_`, then `_`
 * and `-` trimmed from both ends; no key (undefined) when that leaves nothing or more than 48 characters.
 */

/** The source id format (`lambda/shared/source_keys.py` `SOURCE_ID_RE`). */
const SOURCE_ID_RE = /^[a-z0-9][a-z0-9_-]{0,47}$/;

const ACCENTS = /[\u0300-\u036f]/g;
const OUTSIDE_THE_FORMAT = /[^a-z0-9_-]+/g;
const TRIMMED = new Set(['_', '-']);

/** `text` without the `_` and `-` at either end (Python's `str.strip('_-')`), with no backtracking regular expression;
 *  `text` holds only a-z, 0-9, `_` and `-` by then, so its characters are its code units. */
function trimEnds(text: string): string {
  const kept = (character: string): boolean => !TRIMMED.has(character);
  const characters = Array.from(text);
  const start = characters.findIndex(kept);
  if (start === -1) return '';
  const end = characters.length - Array.from(characters).reverse().findIndex(kept);
  return characters.slice(start, end).join('');
}

/** `name`'s key in the source id format, or undefined for a name that has none. */
export function sourceKey(name: string): string | undefined {
  if (SOURCE_ID_RE.test(name)) return name;
  const key = trimEnds(name.normalize('NFKD').replaceAll(ACCENTS, '').toLowerCase().replaceAll(OUTSIDE_THE_FORMAT, '_'));
  return SOURCE_ID_RE.test(key) ? key : undefined;
}

/** `sourceKey(name)`, else the name as it is: what a rule compares a source by, so a name with no key matches only itself. */
export function sourceKeyOrName(name: string): string {
  return sourceKey(name) ?? name;
}
