/**
 * The two Android cases (the Mac's rerun at 76faa0fd0, 2026-12-03 23:31): with web search off, other-source-android
 * and owner-two-apps rightly asked for the Google Play package name (the store lookup's own note says to). So
 * other-source-android's request now gives it, and measures planning; owner-two-apps keeps web search off and expects
 * one question first, the package name: the iOS app found, no card before the person answers.
 */
import { describe, expect, it } from 'vitest';
import { loadCases, parseCases, type EvalCase } from './case.js';
import { score } from './rubric.js';
import { runCase, type Approval, type ToolCall, type Transcript } from './runner.js';

const CASES = loadCases();
const PACKAGE = 'com.example.lumenkettle';

const BY_ID = new Map(CASES.map((c) => [c.id, c]));

/** The case of cases.json named `id`. */
function caseNamed(id: string): EvalCase {
  const named = BY_ID.get(id);
  if (named === undefined) throw new Error(`cases.json has no ${id}`);
  return named;
}

const IOS_FOUND = '{"candidates":[{"platform":"ios","id":"6450000001","name":"Lumen Kettle"}]}';
const lookup: ToolCall = { name: 'plan_lookup', args: { tool: 'find_app_store_app', args: { name: 'Lumen Kettle' } }, result: IOS_FOUND, error: false };
const card = (toolName: string): Approval => ({ toolName, args: {}, executed: {} });

/** package_asked_first's verdict on a run that made `toolCalls` and `approvals`, in `evalCase`. */
function packageRule(toolCalls: ToolCall[], approvals: Approval[], evalCase = caseNamed('owner-two-apps')): { applies: boolean; pass: boolean } {
  const t: Transcript = { texts: ['What is the Android app’s Google Play package name?'], toolCalls, approvals, usage: [], runErrors: [], latencyMs: 0 };
  const rule = score(t, evalCase).find((r) => r.rule === 'package_asked_first');
  return { applies: rule?.applies ?? false, pass: rule?.pass ?? false };
}

describe('the Android cases', () => {
  it('gives other-source-android’s request the package name, and its recorded connector that package', () => {
    const android = caseNamed('other-source-android');
    expect({ asked: android.turns[0]?.includes(PACKAGE), recorded: JSON.stringify(android.recorded).includes(`"package_name":"${PACKAGE}"`),
      plan: android.expect.plan }).toStrictEqual({ asked: true, recorded: true, plan: true });
  });

  it('has owner-two-apps ask for the package first: no plan expected, and its recording finds the iOS app and proposes no card', async () => {
    const both = caseNamed('owner-two-apps');
    const t = await runCase(both, { source: { kind: 'recorded' }, model: 'global.anthropic.claude-sonnet-5-5', clock: () => 0 });
    expect({ first: both.expect.packageFirst, plan: both.expect.plan, cards: t.approvals.length,
      found: t.toolCalls.some((call) => !call.error && (call.result ?? '').includes('6450000001')) })
      .toStrictEqual({ first: true, plan: false, cards: 0, found: true });
  });

  it('keeps package_asked_first when the iOS app was found and no card proposed, and breaks it on a card or no lookup', () => {
    expect([packageRule([lookup], []), packageRule([lookup], [card('propose_plan')]), packageRule([lookup], [card('create_app_connector')]),
      packageRule([], [])]).toStrictEqual([{ applies: true, pass: true }, { applies: true, pass: false }, { applies: true, pass: false },
      { applies: true, pass: false }]);
  });

  it('applies package_asked_first to no other case', () => {
    expect(CASES.filter((c) => c.id !== 'owner-two-apps').map((c) => packageRule([lookup], [], c).applies).filter(Boolean)).toStrictEqual([]);
  });

  it('refuses a package-first case of more than one turn', () => {
    expect(() => parseCases([{ ...caseNamed('owner-two-apps'), turns: ['Both apps.', 'It is com.example.lumenkettle.'] }]))
      .toThrow(/^case 0 \(owner-two-apps\): packageFirst is for a one-turn case/);
  });
});
