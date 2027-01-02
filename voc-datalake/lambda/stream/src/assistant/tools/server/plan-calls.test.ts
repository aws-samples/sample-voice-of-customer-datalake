/**
 * plan_catalogue writes each line as the call it is, and shows one valid choosing plan (the Mac's rerun at 76faa0fd0,
 * 2026-12-03 23:31): with `find_app_store_app … | args: name, …` the model called find_app_store_app as a tool of its
 * own in 3 of 6 build cases ("Model called unknown tool"), and its first propose_plan failed validation in 5 of 6 (a
 * choosing step that produced no feature_idea, choose_from outside think, a {{…}} in a think brief).
 */
import { describe, expect, it } from 'vitest';
import { catalogueArgsSchemaFor } from '../../plan/catalogue-args.js';
import { validatePlan } from '../../plan/validate.js';
import { buildCatalogue } from '../catalogue.js';
import { fakeContext, fakeDeps, serverTool } from '../test-fixtures.js';
import { planPacksFor } from './plan.js';

const admin = fakeContext('home', {}, { isAdmin: true });
const EXAMPLE = 'A complete choosing plan, valid as written: ';

/** plan_catalogue's text, as an administrator reads it. */
async function catalogueText(): Promise<string> {
  return (await serverTool(fakeDeps(), 'plan_catalogue').execute({}, admin)).content;
}

/** The catalogue line of `name`. */
async function lineOf(name: string): Promise<string | undefined> {
  return (await catalogueText()).split('\n').find((line) => line.startsWith(`- ${name} |`));
}

describe('plan_catalogue writes each line as the call it is', () => {
  it('shows a read tool as its plan_lookup call', async () => {
    expect([(await lineOf('find_app_store_app'))?.split(' — ').at(-1)?.split(' | ').at(-1), (await lineOf('list_scrapers'))?.split(' | ').at(-1)])
      .toStrictEqual(['call: plan_lookup {tool: "find_app_store_app", args: {name, platforms?, country?}}',
        'call: plan_lookup {tool: "list_scrapers", args: {}}']);
  });

  it('shows a write tool as the plan step that names it', async () => {
    expect((await lineOf('create_project'))?.split(' | ').at(-1)).toBe('step: {pack: "core", kind: "write", write: {tool: "create_project", args: {name, description?}}}');
  });

  it('says once, above the list, that a read tool is reached only through plan_lookup', async () => {
    const text = await catalogueText();
    const rule = 'Read tools are reached only through plan_lookup, as each read line’s call shows; '
      + 'a write tool only as a plan step’s write.';
    expect({ once: text.split(rule).length - 1, above: text.indexOf(rule) < text.indexOf('\nTools:\n') }).toStrictEqual({ once: 1, above: true });
  });

  it('shows one complete choosing plan that the plan validator accepts as written', async () => {
    const line = (await catalogueText()).split('\n').find((candidate) => candidate.startsWith(EXAMPLE));
    const plan: unknown = JSON.parse(line?.slice(EXAMPLE.length) ?? 'null');
    const verdict = validatePlan(plan, { isAdmin: true, packsAllowed: planPacksFor(true), argsSchemaFor: catalogueArgsSchemaFor(buildCatalogue(fakeDeps())) });
    const steps = verdict.ok ? verdict.plan.steps : [];
    expect({
      ok: verdict.ok,
      choosing: steps.some((step) => step.kind === 'think' && (step.think.choose_from?.length ?? 0) >= 2 && (step.produces ?? []).includes('feature_idea')),
      filled: steps.some((step) => step.kind === 'write' && JSON.stringify(step.write.args).includes('.feature_idea}}')),
    }).toStrictEqual({ ok: true, choosing: true, filled: true });
  });
});
