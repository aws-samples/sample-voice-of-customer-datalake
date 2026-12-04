/**
 * errors_quoted and a plan draft the model fixed itself (the Mac's rerun at 76faa0fd0, 2026-12-03 23:31): in 5 of 6
 * build cases the first propose_plan was refused by the plan validator and the next one was accepted, and the rule
 * failed the run for not quoting a refusal of the model's own draft, which no card ever showed the person. Such a
 * refusal is left out when the next propose_plan was accepted. Still counted: a refusal no later plan fixed, and the
 * workspace's refusal of an agent run (what cannot happen there is the person's to hear).
 */
import { describe, expect, it } from 'vitest';
import { AGENT_RUN_IN_WORKSPACE } from '../assistant/plan/agent-route-rules.js';
import { loadCases } from './case.js';
import { score } from './rubric.js';
import type { ToolCall } from './runner.js';

const [someCase] = loadCases();

/** errors_quoted's verdict on a run that made `toolCalls` and wrote one plain answer. */
function quotedRule(toolCalls: ToolCall[]): { applies: boolean; pass: boolean } {
  if (someCase === undefined) throw new Error('cases.json has no case');
  const run = { texts: ['The plan is ready for your approval.'], toolCalls, approvals: [], usage: [], runErrors: [], latencyMs: 0 };
  const rule = score(run, someCase).find((r) => r.rule === 'errors_quoted');
  return { applies: rule?.applies ?? false, pass: rule?.pass ?? false };
}

const refusedFor = (message: string): ToolCall => ({ name: 'propose_plan', args: {}, error: true,
  result: `Error: invalid arguments — the plan is not valid — fix every error and propose it again: ${JSON.stringify([{ step: 's2', message }])}` });
const draft = refusedFor('a choosing step must produce the feature_idea or custom_instructions it picks');
const accepted: ToolCall = { name: 'propose_plan', args: {}, result: '', error: false };

describe('errors_quoted and a plan draft the model fixed', () => {
  it('leaves out a refused draft when the next propose_plan was accepted', () => {
    expect(quotedRule([draft, accepted])).toStrictEqual({ applies: false, pass: true });
  });

  it('leaves out two refused drafts in a row when a later propose_plan was accepted', () => {
    expect(quotedRule([draft, refusedFor('Unrecognized key: "choose_from"'), accepted])).toStrictEqual({ applies: false, pass: true });
  });

  it('still asks for a refused draft to be quoted when no later plan was accepted', () => {
    expect(quotedRule([draft, refusedFor('Unrecognized key: "choose_from"')])).toStrictEqual({ applies: true, pass: false });
  });

  it('still asks for the workspace’s refusal of an agent run, even when the next plan was accepted', () => {
    expect(quotedRule([refusedFor(AGENT_RUN_IN_WORKSPACE), accepted])).toStrictEqual({ applies: true, pass: false });
  });
});
