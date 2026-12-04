/**
 * The catalogue and plan guidance slips of the Mac's runs at 7.269.00 (the owner's build request live on b-, and the Haiku
 * 5.5 eval, 2026-12-04): the first propose_plan was refused with "create_project is not a write tool of pack project";
 * `wait.for` was written with an invalid discriminator in 3 cases; `list_agents` was called as a tool in 2; and an app
 * connector's import step was titled "Import every configured review page".
 */
import { describe, expect, it } from 'vitest';
import { catalogueArgsSchemaFor } from '../../plan/catalogue-args.js';
import { planWriteTools } from '../../plan/schema.js';
import { validatePlan } from '../../plan/validate.js';
import { buildCatalogue } from '../catalogue.js';
import { TOOL_PACKS } from '../../contract.js';
import { buildToolGuidance } from '../guidance.js';
import { toolsetOf } from '../registry.js';
import { fakeContext, fakeDeps, serverTool } from '../test-fixtures.js';
import { planPacksFor } from './plan.js';

const IMPORT_EXAMPLE = 'A complete import, valid as written: ';
/** The guidance of a run that loads every pack. */
const GUIDANCE = buildToolGuidance(toolsetOf([...TOOL_PACKS], buildCatalogue(fakeDeps())));

/** plan_catalogue's text, as an administrator reads it. */
async function catalogue(): Promise<string> {
  return (await serverTool(fakeDeps(), 'plan_catalogue').execute({}, fakeContext('home', {}, { isAdmin: true }))).content;
}

describe('the catalogue and plan guidance slips of 7.269.00', () => {
  it('(3) shows each write tool’s step with the pack the plan validator accepts it in, and lists no card-only write', async () => {
    const steps = [...(await catalogue()).matchAll(/step: \{pack: "([a-z_]+)", kind: "write", write: \{tool: "([a-z_]+)"/g)]
      .map(([, pack, tool]) => ({ pack, tool }));
    const refused = steps.filter(({ pack, tool }) => !planWriteTools(pack as Parameters<typeof planWriteTools>[0]).includes(tool ?? ''));
    const listed = (await catalogue()).split('\n').filter((line) => line.startsWith('- save_categories |') || line.startsWith('- import_reviews |'));
    expect({ some: steps.length > 20, refused, project: steps.find(({ tool }) => tool === 'create_project')?.pack, listed })
      .toStrictEqual({ some: true, refused: [], project: 'core', listed: [] });
  });

  it('(5) shows one complete import with its source_run wait, which the plan validator accepts as written', async () => {
    const line = (await catalogue()).split('\n').find((candidate) => candidate.startsWith(IMPORT_EXAMPLE));
    const verdict = validatePlan(JSON.parse(line?.slice(IMPORT_EXAMPLE.length) ?? 'null'),
      { isAdmin: true, packsAllowed: planPacksFor(true), argsSchemaFor: catalogueArgsSchemaFor(buildCatalogue(fakeDeps())) });
    const waits = verdict.ok ? verdict.plan.steps.filter((step) => step.kind === 'wait').map((step) => step.wait.for) : [];
    expect({ ok: verdict.ok, waits }).toStrictEqual({ ok: true, waits: ['source_run'] });
  });

  it('(6) writes the routing lookups as plan_lookup calls, never a bare tool name', () => {
    const plan = GUIDANCE;
    expect({ call: plan.includes('plan_lookup {tool: "list_agents", args: {}}'), bare: plan.includes('plan_lookup list_agents') })
      .toStrictEqual({ call: true, bare: false });
  });

  it('(4) titles each import for its kind of source, an app connector’s too', () => {
    const plan = GUIDANCE;
    expect(['"Import every configured App Store app"', '"Import every configured Google Play app"', '"Import every configured review page"']
      .map((title) => plan.includes(title))).toStrictEqual([true, true, true]);
  });
});
