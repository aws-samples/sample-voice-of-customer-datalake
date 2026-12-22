/**
 * Tool-shaped text, dropped from what the person is shown and what is stored as said (7.627.00: the second guard, the
 * first being that the voice model has no tool).
 *
 * The voice model is given no tool (prompt.ts `sessionSetup`), so nothing it writes should look like a call; if it
 * still writes one (`<call name="cite">…</call>`, a `<tool_use>` block, an `<invoke>` of a function-calling format),
 * the transcript drops it from a turn's joined text before the caption, the stored turn, the rollover history and the
 * saved document see it. A complete element goes with its content; an opening tag with no close after it (whole, or
 * cut off mid-tag) goes with everything after it, as the call's content is still coming or never came (speech has no
 * `<`); a lone closing tag goes on its own.
 */

const NAMES = 'call|tool_call|tool_use|tool|function_calls|function_call|invoke|parameter';
const ELEMENT = new RegExp(`<(${NAMES})\\b[^>]*>[\\s\\S]*?</\\1\\s*>`, 'giu');
const OPEN_TO_END = new RegExp(`<(?:${NAMES})\\b[\\s\\S]*$`, 'iu');
const CLOSE = new RegExp(`</(?:${NAMES})\\b[^>]*>`, 'giu');

/** `text` without tool-shaped elements and tags, its spaces collapsed where they went. */
export function withoutToolShaped(text: string): string {
  const kept = text.replaceAll(ELEMENT, ' ').replace(OPEN_TO_END, ' ').replaceAll(CLOSE, ' ');
  return kept === text ? text : kept.replaceAll(/\s+/gu, ' ').trim();
}
