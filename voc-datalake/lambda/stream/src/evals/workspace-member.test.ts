/**
 * A case set in a workspace runs as a member of it (voc-lead, 2026-12-03 19:58: find the context the eval's lookups
 * lack). The runner gave the runtime no session store, so resolveSessionOwner had no membership and every named
 * workspace's reads were refused ("You are not a member of this workspace"), though the case's person is in it.
 */
import { describe, expect, it } from 'vitest';
import { bedrockEvents, streamOf } from '../assistant/runtime/__fixtures__/fakes.js';
import { NOT_A_MEMBER_TO_READ } from '../assistant/tools/read-scope.js';
import { loadCases } from './case.js';
import { runCase } from './runner.js';

/** The answer plan_lookup of list_source_runs gives in the case of cases.json named `id`, on a stub model that asks it once. */
async function sourceRunsAnswer(id: string): Promise<string> {
  const [evalCase] = loadCases().filter((c) => c.id === id);
  if (evalCase === undefined) throw new Error(`no case ${id}`);
  const calls = { n: 0 };
  const converse = () => {
    calls.n += 1;
    return streamOf(bedrockEvents(calls.n === 1
      ? { toolUses: [{ id: 'tu1', name: 'plan_lookup', input: { tool: 'list_source_runs', args: {} } }] } : { text: 'done' }));
  };
  const transcript = await runCase(evalCase, { source: { kind: 'real', converse }, model: 'global.anthropic.claude-haiku-5-5' });
  return transcript.toolCalls[0]?.result ?? '';
}

describe('a case in a workspace', () => {
  it('reads as a member of it: plan_lookup of list_source_runs answers, not "not a member"', async () => {
    const answer = await sourceRunsAnswer('in-a-workspace');
    expect({ refused: answer.includes(NOT_A_MEMBER_TO_READ), answers: answer.includes('"sources"') }).toStrictEqual({ refused: false, answers: true });
  });
});
