/**
 * A text without given characters at either end, by a linear scan (no backtracking regular expression). Shared with the
 * web app through `@stream/lib/trim-ends` (browser-safe: no imports): the source key's `_`/`-` trim
 * (tools/source-key.ts) and the legal basis check's punctuation around a word (frontend utils/legalBasis.ts).
 */

/** `text` without the characters of `leading` at its start and of `trailing` at its end (by code point). */
export function trimEnds(text: string, leading: ReadonlySet<string>, trailing: ReadonlySet<string> = leading): string {
  const characters = Array.from(text);
  const start = characters.findIndex((character) => !leading.has(character));
  if (start === -1) return '';
  const end = characters.length - Array.from(characters).reverse().findIndex((character) => !trailing.has(character));
  return characters.slice(start, end).join('');
}
