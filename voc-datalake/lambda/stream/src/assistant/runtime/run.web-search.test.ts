/**
 * The chat run hands its tools the web search it actually offers: on only when the request asks for it AND the
 * deployment has it configured. plan_catalogue, plan_lookup and find_app_store_app read `ctx.props.useWebSearch`, so a
 * request that asks for web search where none is configured must not make them list or call a search that fails.
 */
import { describe, expect, it } from 'vitest';
import { parseLambdaEvent } from './event.js';
import { runAssistant } from './run.js';
import { fakeServerTool, fakeToolset, lambdaEvent, recordingEmitter, runBody } from './__fixtures__/fakes.js';
import { harness, silenceConsole } from './__fixtures__/harness.js';

silenceConsole();

const PAGE = { kind: 'dashboard', path: '/' } as const;

async function flagSeen(asked: boolean | undefined, configured: boolean): Promise<(boolean | undefined)[]> {
  const seen: (boolean | undefined)[] = [];
  const tool = fakeServerTool('search_feedback', (_input, ctx) => {
    seen.push(ctx.props.useWebSearch);
    return Promise.resolve({ content: 'none' });
  });
  const h = harness([{ toolUses: [{ id: 't1', name: 'search_feedback', input: { query: 'late' } }] }, { text: 'done' }], fakeToolset([tool]));
  const forwardedProps = { page: PAGE, ...(asked === undefined ? {} : { useWebSearch: asked }) };
  const { persisted } = await runAssistant(parseLambdaEvent(lambdaEvent(runBody({ forwardedProps }))), recordingEmitter().emitter,
    { ...h.deps, webSearchConfigured: () => configured });
  await persisted;
  return seen;
}

describe('the web search a chat run hands its tools', () => {
  it('is on only when the request asks for it and the deployment has it configured', async () => {
    expect([await flagSeen(true, true), await flagSeen(true, false)]).toStrictEqual([[true], [false]]);
  });

  it('is off when the request does not ask for it, configured or not', async () => {
    expect([await flagSeen(false, true), await flagSeen(undefined, true)]).toStrictEqual([[false], [false]]);
  });
});
