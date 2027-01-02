/**
 * 8.00.00 (Q5): a client tool's `prepare` (runtime/tool-calls.ts) is the server step between the model's call and its
 * approval card: the card's arguments (TOOL_CALL_ARGS, what the SPA executes) are the prepared ones, and a prepare
 * that fails refuses the card, so nothing unchecked is proposed.
 */
import { describe, expect, it } from 'vitest';
import { fakeToolset, runBody } from './__fixtures__/fakes.js';
import {
  errorToolResult,
  finished,
  harness,
  lastToolCallArgs,
  lastUserContent,
  run,
  silenceConsole,
  updateDocument,
} from './__fixtures__/harness.js';
import { AssistantToolError } from '../tools/errors.js';
import { nth } from '../../lib/nth-fixtures.js';
import type { ClientToolDefinition } from '../types.js';

silenceConsole();

const CALL = { toolUses: [{ id: 'tu_d', name: 'update_document', input: {} }] };

function withPrepare(prepare: ClientToolDefinition['prepare']): ClientToolDefinition {
  return { ...updateDocument, prepare };
}

describe('a client tool with a prepare step', () => {
  it('raises its card with the prepared arguments', async () => {
    const tool = withPrepare((args) => Promise.resolve({ ...args, content: 'x (illustrative quote)' }));
    const events = await run(runBody(), harness([CALL], fakeToolset([tool])));

    expect(lastToolCallArgs(events)).toStrictEqual(
      { project_id: 'p1', document_id: 'd1', content: 'x (illustrative quote)', change_summary: 's' });
    expect(finished(events)).toMatchObject({ outcome: { type: 'interrupt' } });
  });

  it('refuses the card when the step fails, and tells the model', async () => {
    const tool = withPrepare(() => Promise.reject(new AssistantToolError('unavailable', 'the check is down')));
    const h = harness([CALL, { text: 'Could not check it.' }], fakeToolset([tool]));
    const events = await run(runBody(), h);

    expect(lastUserContent(nth(h.calls, 1))).toStrictEqual(errorToolResult('tu_d',
      'Error: could not check the text before proposing update_document (the check is down). Try again.'));
    expect(finished(events)).toMatchObject({ outcome: { type: 'success' } });
  });
});
