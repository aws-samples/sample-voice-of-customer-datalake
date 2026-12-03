/**
 * errors_quoted and an argument error the model fixed itself (the Mac's rerun at 4bd8925fe, 2026-12-03 22:05: every
 * build case's first `plan_lookup find_app_store_app {query}` was refused as invalid arguments, the next one with
 * `{name}` answered, and the rule then failed the run for not quoting an error nobody needed to hear). A wrong
 * argument name (an unrecognized key, a missing argument) that the next call of the same tool (through plan_lookup: the
 * same looked-up tool) answered is not the person's to read; a service error is, retried or not, and so are a refused
 * value and a wrong name no next call of that tool answered.
 */
import { describe, expect, it } from 'vitest';
import { loadCases } from './case.js';
import { score } from './rubric.js';
import type { ToolCall } from './runner.js';

const [anyCase] = loadCases();

/** errors_quoted's verdict (applies, pass) on a run that made `toolCalls` and wrote `text`. */
function verdict(toolCalls: ToolCall[], text = 'Found Lumen Kettle on the App Store: 6450000001.'): { applies: boolean; pass: boolean } {
  if (anyCase === undefined) throw new Error('cases.json has no case');
  const rule = score({ texts: [text], toolCalls, approvals: [], usage: [], runErrors: [], latencyMs: 0 }, anyCase)
    .find((r) => r.rule === 'errors_quoted');
  return { applies: rule?.applies ?? false, pass: rule?.pass ?? false };
}

const BAD_ARGS = 'Error: Invalid arguments — name: Invalid input: expected string, received undefined; Unrecognized key: "query"';
const lookup = (tool: string, args: Record<string, unknown>, result: string, error: boolean): ToolCall =>
  ({ name: 'plan_lookup', args: { tool, args }, result, error });
const found = lookup('find_app_store_app', { name: 'Lumen Kettle' }, '{"candidates":[{"id":"6450000001"}]}', false);

describe('errors_quoted and a call the model retried', () => {
  it('leaves out an argument error the same lookup answered on its next try', () => {
    expect(verdict([lookup('find_app_store_app', { query: 'Lumen Kettle' }, BAD_ARGS, true), found])).toStrictEqual({ applies: false, pass: true });
  });

  it('still asks for a service error to be quoted, even when a retry answered', () => {
    const down = lookup('find_app_store_app', { name: 'Lumen Kettle' }, 'Error: The Scrapers service failed (HTTP 500). Try again later.', true);
    expect(verdict([down, found])).toStrictEqual({ applies: true, pass: false });
  });

  it('still asks for an argument error to be quoted when only another tool answered after it', () => {
    const other = lookup('list_scrapers', {}, '{"connectors":[]}', false);
    expect(verdict([lookup('find_app_store_app', { query: 'Lumen Kettle' }, BAD_ARGS, true), other])).toStrictEqual({ applies: true, pass: false });
  });

  it('still asks for a refused value to be quoted, even when a retry with another value answered', () => {
    const tooFar = lookup('find_app_store_app', { name: 'Lumen Kettle', country: 'usa' },
      'Error: Invalid arguments — country: Too big: expected string to have <=2 characters', true);
    expect(verdict([tooFar, found])).toStrictEqual({ applies: true, pass: false });
  });

  it('still asks for a wrong name to be quoted when the tool’s next call did not answer, though a later one did', () => {
    const wrong = lookup('find_app_store_app', { query: 'Lumen Kettle' }, BAD_ARGS, true);
    const down = lookup('find_app_store_app', { name: 'Lumen Kettle' }, 'Error: The Scrapers service failed (HTTP 500). Try again later.', true);
    const quoted = 'The Scrapers service failed (HTTP 500). Try again later.';
    expect(verdict([wrong, down, found], quoted)).toStrictEqual({ applies: true, pass: false });
  });

  it('still asks for it when the answer came before the error, not after', () => {
    expect(verdict([found, lookup('find_app_store_app', { query: 'Lumen Kettle' }, BAD_ARGS, true)])).toStrictEqual({ applies: true, pass: false });
  });
});
