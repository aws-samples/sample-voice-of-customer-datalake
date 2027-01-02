import type { ConverseCommand, ConverseCommandOutput } from '@aws-sdk/client-bedrock-runtime';
import { describe, expect, it } from 'vitest';
import { canonicalWriteFingerprint } from '../assistant/plan/fingerprint.js';
import { THINK_DEFAULT_OUTPUT } from '../assistant/plan/outputs.js';
import { buildCatalogue } from '../assistant/tools/catalogue.js';
import { AssistantToolError } from '../assistant/tools/errors.js';
import type { ApiCall } from '../assistant/tools/internal-api.js';
import { fakeDeps } from '../assistant/tools/test-fixtures.js';
import { SAMPLE_WORKFLOW } from '../assistant/tools/client/new-tools-fixtures.js';
import { currentAttribution, resetAttribution } from '../lib/usage-meter.js';
import type { PlanStepDeps } from './deps.js';
import { FIXTURE_MODEL_ID, answerFromRoutes, planStepDeps } from './deps-fixtures.js';
import { MAX_FREE_FIELD_CHARS, cleanFreeText } from './free-fields.js';
import { matchesDefinition } from './matching.js';
import { runPlanStep } from './run-step.js';
import { thinkTools } from './think.js';

const PLAN = 'pl_0123456789ab';
const USER_CLAIMS = { sub: 'sub-1', 'cognito:username': 'jane', 'cognito:groups': 'users', 'voc:acting_subject': 'sub-1', 'voc:principal': `plan:${PLAN}` };
const ADMIN_CLAIMS = { ...USER_CLAIMS, 'cognito:groups': 'admins,users' };

function text(answer: string, stopReason: ConverseCommandOutput['stopReason'] = 'end_turn'): ConverseCommandOutput {
  return { output: { message: { role: 'assistant', content: [{ text: answer }] } }, stopReason, $metadata: {}, metrics: undefined, usage: undefined };
}

interface Harness {
  deps: PlanStepDeps;
  calls: { call: ApiCall; claims: Record<string, unknown> }[];
  commands: ConverseCommand[];
}

function harness(routes: Record<string, unknown> = {}, answers: ConverseCommandOutput[] = []): Harness {
  const calls: Harness['calls'] = [];
  const commands: ConverseCommand[] = [];
  const queue = [...answers];
  return {
    calls,
    commands,
    deps: planStepDeps({
      invoke: (call, claims) => {
        calls.push({ call, claims: { ...claims } });
        return answerFromRoutes(routes, call);
      },
      converse: (command) => {
        commands.push(command);
        const next = queue.shift();
        return next === undefined ? Promise.reject(new Error('no answer queued')) : Promise.resolve(next);
      },
    }),
  };
}

const writeStep = (tool: string, args: Record<string, unknown>, extra: Record<string, unknown> = {}) => ({
  id: 's2', pack: 'core', kind: 'write', title: 'Create the project', write: { tool, args }, produces: ['project_id'], ...extra,
});
const event = (step: unknown, extra: Record<string, unknown> = {}) => ({ plan_id: PLAN, step, resolved: {}, think_outputs: {}, claims: USER_CLAIMS, ...extra });
const CREATED = { 'POST /projects': { success: true, project: { project_id: 'proj_9' } } };

describe('write steps that match their definition', () => {
  it('run the declared write as the approver and report its declared outputs', async () => {
    const h = harness(CREATED);
    const result = await runPlanStep(event(writeStep('create_project', { name: 'Ancillaries' })), h.deps);
    expect(result).toStrictEqual({
      status: 'done', outputs: { project_id: 'proj_9' }, model_calls: 0, fingerprint: canonicalWriteFingerprint('create_project', { name: 'Ancillaries' }),
    });
    expect(h.calls[0]?.call).toMatchObject({ fn: 'projects', method: 'POST', path: '/projects', body: { name: 'Ancillaries' } });
    expect(h.calls[0]?.claims).toStrictEqual(USER_CLAIMS);
  });

  it('name the workspace the plan was approved in to the write, as the claims the invoker sends as a header', async () => {
    const h = harness(CREATED);
    const claims = { ...USER_CLAIMS, 'voc:workspace': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' };
    await runPlanStep(event(writeStep('create_project', { name: 'Ancillaries' }), { claims }), h.deps);
    expect(h.calls[0]?.claims).toStrictEqual(claims);
  });

  it("count the step's model calls to the workspace the plan was approved in, else the deployment (lib/usage-meter.ts)",
    async () => {
      resetAttribution();
      const claims = { ...USER_CLAIMS, 'voc:workspace': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' };
      await runPlanStep(event(writeStep('create_project', { name: 'Ancillaries' }), { claims }), harness(CREATED).deps);
      expect(currentAttribution()).toBe('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8');
      await runPlanStep(event(writeStep('create_project', { name: 'Ancillaries' })), harness(CREATED).deps);
      expect(currentAttribution()).toBe('DEPLOYMENT');
    });

  it('report the methodology block a methodology step\u2019s route answered, for the conductor to journal', async () => {
    const block = { step: 'prd', skipped: [{ step: 'prfaq', reason: 'missing' }], warnings: [{ code: 'missing_upstream', message: 'm', step: 'prfaq' }], evidence: null };
    const h = harness({ 'POST /projects/proj_9/document': { success: true, job_id: 'job_prd', methodology: block } });
    const args = { project_id: 'proj_9', doc_type: 'prd', title: 'Seat map PRD', feature_idea: 'A live seat map' };
    const step = { id: 's3', pack: 'project', kind: 'write', title: 'Write the PRD', write: { tool: 'generate_document', args }, produces: ['job_id'] };
    const result = await runPlanStep(event(step), h.deps);
    expect(result).toMatchObject({ status: 'done', outputs: { job_id: 'job_prd' }, methodology: block });
  });

  it('report no methodology block for a write whose route answers none', async () => {
    const result = await runPlanStep(event(writeStep('create_project', { name: 'Ancillaries' })), harness(CREATED).deps);
    expect(result).not.toHaveProperty('methodology');
  });

  it('fill a reference from the earlier step\u2019s recorded output', async () => {
    const h = harness({ 'POST /projects/proj_9/personas/generate': { success: true, job_id: 'job_1' } });
    const step = { id: 's3', pack: 'project', kind: 'write', title: 'Personas', after: ['s2'], write: { tool: 'generate_personas', args: { project_id: '{{s2.project_id}}', persona_count: 4 } }, produces: ['job_id'] };
    const result = await runPlanStep(event(step, { resolved: { 's2.project_id': 'proj_9' } }), h.deps);
    expect(result).toMatchObject({ status: 'done', outputs: { job_id: 'job_1' }, model_calls: 0 });
    expect(h.calls[0]?.call.body).toMatchObject({ persona_count: 4, days: 30 });
  });

  it('fail when a referenced output was never recorded', async () => {
    const step = { id: 's3', pack: 'project', kind: 'write', title: 'Personas', after: ['s2'], write: { tool: 'generate_personas', args: { project_id: '{{s2.project_id}}', persona_count: 4 } } };
    expect(await runPlanStep(event(step), harness().deps)).toMatchObject({ status: 'failed', error: expect.stringContaining('s2.project_id') });
  });

  it('write a {{free}} field with one bounded model call, using only the declared field', async () => {
    const h = harness(CREATED, [text('Sure: {"description": "Hotels\\u0007, cars and eSIM.", "name": "Hijacked"}')]);
    const result = await runPlanStep(event(writeStep('create_project', { name: 'Ancillaries', description: '{{free}}' }), { think_outputs: { 's1.summary': 'Reviews ask for bundles.' } }), h.deps);
    expect(result).toMatchObject({ status: 'done', model_calls: 1 });
    expect(h.calls[0]?.call.body).toStrictEqual({ name: 'Ancillaries', description: 'Hotels , cars and eSIM.' });
    expect(h.commands[0]?.input.inferenceConfig?.maxTokens).toBe(3000);
  });

  it('asks for approval when the written free text breaks the tool\u2019s own bound', async () => {
    const h = harness(CREATED, [text(JSON.stringify({ description: 'x'.repeat(9000) }))]);
    const result = await runPlanStep(event(writeStep('create_project', { name: 'A', description: '{{free}}' })), h.deps);
    expect(result).toMatchObject({ status: 'needs_approval', pending: { tool: 'create_project', reason: expect.stringContaining('validation') } });
    expect(h.calls).toStrictEqual([]);
  });

  it('use a stable edit id per step, so a retried document edit is the same edit', async () => {
    const h = harness({ 'PUT /projects/p1/documents/d1': { document: { document_id: 'd2' } } });
    const step = { id: 's4', pack: 'project', kind: 'write', title: 'Edit', write: { tool: 'update_document', args: { project_id: 'p1', document_id: 'd1', content: '# New', change_summary: 'Rewrite' } } };
    await runPlanStep(event(step), h.deps);
    expect(h.calls[0]?.call.body).toMatchObject({ edit_id: `${PLAN}-s4` });
  });
});

describe('write steps that need a card', () => {
  it('asks again for a never-pre-approvable tool even when the plan lists it', async () => {
    const h = harness();
    const step = { id: 's1', pack: 'project', kind: 'write', title: 'Delete', write: { tool: 'delete_document', args: { project_id: 'p1', document_id: 'd1', reason: 'Old' } } };
    const result = await runPlanStep(event(step), h.deps);
    expect(result).toMatchObject({ status: 'needs_approval', pending: { tool: 'delete_document', args: { project_id: 'p1', document_id: 'd1', reason: 'Old' } } });
    expect(h.calls).toStrictEqual([]);
  });

  it('asks when a literal no longer matches what was approved (a literal the schema rewrites)', async () => {
    const h = harness(CREATED);
    expect(await runPlanStep(event(writeStep('create_project', { name: '  Ancillaries ' })), h.deps)).toMatchObject({ status: 'needs_approval', pending: { reason: expect.stringContaining('differs') } });
    expect(h.calls).toStrictEqual([]);
  });

  it('asks again when the approved pending write\u2019s fingerprint does not match its arguments', async () => {
    const h = harness(CREATED);
    const approved = { tool: 'delete_document', args: { project_id: 'p1', document_id: 'OTHER', reason: 'Old' }, fingerprint: canonicalWriteFingerprint('delete_document', { project_id: 'p1', document_id: 'd1', reason: 'Old' }) };
    const step = { id: 's1', pack: 'project', kind: 'write', title: 'Delete', write: { tool: 'delete_document', args: { project_id: 'p1', document_id: 'd1', reason: 'Old' } } };
    expect(await runPlanStep(event(step, { approved_pending: approved }), h.deps)).toMatchObject({ status: 'needs_approval' });
    expect(h.calls).toStrictEqual([]);
  });

  it('runs exactly the approved pending write when its fingerprint matches', async () => {
    const args = { project_id: 'p1', document_id: 'd1', reason: 'Old' };
    const h = harness({ 'DELETE /projects/p1/documents/d1': { success: true } });
    const step = { id: 's1', pack: 'project', kind: 'write', title: 'Delete', write: { tool: 'delete_document', args } };
    const result = await runPlanStep(event(step, { approved_pending: { tool: 'delete_document', args, fingerprint: canonicalWriteFingerprint('delete_document', args) } }), h.deps);
    expect(result).toMatchObject({ status: 'done', outputs: {}, model_calls: 0 });
    expect(h.calls.map((c) => c.call.method)).toStrictEqual(['DELETE']);
  });

  it('asks again when the schema would rewrite the approved arguments (the run would not be the approved write)', async () => {
    const args = { name: '  Edited by the user ' };
    const h = harness(CREATED);
    const result = await runPlanStep(event(writeStep('create_project', { name: 'Ancillaries' }), { approved_pending: { tool: 'create_project', args, fingerprint: canonicalWriteFingerprint('create_project', args) } }), h.deps);
    expect(result).toMatchObject({ status: 'needs_approval' });
    expect(h.calls).toStrictEqual([]);
  });

  it('reports the approved fingerprint for the approved write it ran', async () => {
    const args = { name: 'Edited by the user' };
    const result = await runPlanStep(event(writeStep('create_project', { name: 'Ancillaries' }), { approved_pending: { tool: 'create_project', args, fingerprint: canonicalWriteFingerprint('create_project', args) } }), harness(CREATED).deps);
    expect(result).toMatchObject({ status: 'done', fingerprint: canonicalWriteFingerprint('create_project', args) });
  });

  it('runs an approved create_project whose fingerprint matches', async () => {
    const args = { name: 'Edited by the user' };
    const h = harness(CREATED);
    const result = await runPlanStep(event(writeStep('create_project', { name: 'Ancillaries' }), { approved_pending: { tool: 'create_project', args, fingerprint: canonicalWriteFingerprint('create_project', args) } }), h.deps);
    expect(result).toMatchObject({ status: 'done', outputs: { project_id: 'proj_9' }, model_calls: 0 });
    expect(h.calls[0]?.call.body).toStrictEqual(args);
  });
});

describe('matchesDefinition', () => {
  const declared = { project_id: 'proj_9', name: 'A', description: '{{free}}' };

  it('accepts the declared literals with the free field written', () => {
    expect(matchesDefinition(declared, { project_id: 'proj_9', name: 'A', description: 'Text' })).toBe(true);
  });

  it.each([
    ['a changed literal', { project_id: 'proj_9', name: 'B', description: 'Text' }],
    ['a changed target', { project_id: 'proj_X', name: 'A', description: 'Text' }],
    ['an extra key', { project_id: 'proj_9', name: 'A', description: 'Text', visibility: 'public' }],
    ['an unfilled free field', { project_id: 'proj_9', name: 'A' }],
  ])('refuses %s', (_label, final) => {
    expect(matchesDefinition(declared, final)).toBe(false);
  });
});

describe('free text', () => {
  it('strips control characters, keeps newlines and caps the length', () => {
    expect(cleanFreeText(' a\u0000b\nc ')).toBe('a b\nc');
    expect(cleanFreeText('x'.repeat(MAX_FREE_FIELD_CHARS + 50))).toHaveLength(MAX_FREE_FIELD_CHARS);
  });
});

describe('preconditions, fallbacks and admin gating', () => {
  const connector = { id: 's1', pack: 'scrapers', kind: 'write', title: 'Connect', write: { tool: 'create_app_connector', args: { source: 'app_reviews_ios', app_name: 'ExampleAir iOS', app_id: '1234567890' } }, produces: ['app_config_id'] };

  it('refuses an admin-only write when the claims carry no admins group', async () => {
    const h = harness();
    expect(await runPlanStep(event(connector), h.deps)).toMatchObject({ status: 'failed', error: expect.stringContaining('administrator') });
    expect(h.calls).toStrictEqual([]);
  });

  it('fails without writing when the app is already configured', async () => {
    const h = harness({ 'GET /integrations/app_reviews_ios/apps': { apps: [{ app_name: 'ExampleAir iOS', app_id: '1234567890' }] } });
    expect(await runPlanStep(event(connector, { claims: ADMIN_CLAIMS }), h.deps)).toMatchObject({ status: 'failed', error: expect.stringContaining('already configured') });
    expect(h.calls.map((c) => c.call.method)).toStrictEqual(['GET']);
  });

  it('creates the connector and reports its config id', async () => {
    const h = harness({ 'GET /integrations/app_reviews_ios/apps': { apps: [] }, 'POST /integrations/app_reviews_ios/apps': { success: true, app: { id: 'app_7' } } });
    expect(await runPlanStep(event(connector, { claims: ADMIN_CLAIMS }), h.deps)).toMatchObject({ status: 'done', outputs: { app_config_id: 'app_7' }, model_calls: 0 });
  });

  it('fails without any API call when the store has no such app (an invented id never becomes a connector)', async () => {
    const h = harness({ 'GET /integrations/app_reviews_ios/apps': { apps: [] }, 'POST /integrations/app_reviews_ios/apps': { success: true, app: { id: 'app_7' } } });
    const asked: string[] = [];
    h.deps.lookupStoreApp = (platform, id) => {
      asked.push(`${platform}:${id}`);
      return Promise.resolve({ status: 'missing' });
    };
    expect(await runPlanStep(event(connector, { claims: ADMIN_CLAIMS }), h.deps))
      .toMatchObject({ status: 'failed', error: expect.stringContaining('No App Store app has id 1234567890') });
    expect(asked).toStrictEqual(['ios:1234567890']);
    expect(h.calls).toStrictEqual([]);
  });

  it('still creates the connector when the store could not be read', async () => {
    const h = harness({ 'GET /integrations/app_reviews_ios/apps': { apps: [] }, 'POST /integrations/app_reviews_ios/apps': { success: true, app: { id: 'app_7' } } });
    h.deps.lookupStoreApp = () => Promise.resolve({ status: 'unknown', reason: 'The App Store answered HTTP 503' });
    expect(await runPlanStep(event(connector, { claims: ADMIN_CLAIMS }), h.deps)).toMatchObject({ status: 'done', outputs: { app_config_id: 'app_7' } });
  });

  it('files a refused company-memory edit as a proposal', async () => {
    const h = harness({ 'PUT /memory/mem_1': new AssistantToolError('not_permitted', 'Not permitted.'), 'POST /memory': { memory: { memory_id: 'mem_2', status: 'proposed' } } });
    const step = { id: 's1', pack: 'core', kind: 'write', title: 'Memory', write: { tool: 'update_company_memory', args: { memory_id: 'mem_1', previous_statement: 'A', statement: 'B', kind: 'product', supporters: 2, reason: 'Changed' } } };
    expect(await runPlanStep(event(step), h.deps)).toMatchObject({ status: 'done', outputs: { memory_id: 'mem_2' }, model_calls: 0 });
  });

  describe('a save of a flow other automations run (7.52.00, 409 shared_flow)', () => {
    const args = { workflow_id: 'wf_1', expected_revision: 2, definition: SAMPLE_WORKFLOW, change_summary: 'Loop' };
    const confirmed = { ...args, confirm_shared: true };
    const step = { id: 's1', pack: 'agents', kind: 'write', title: 'Save the flow', write: { tool: 'update_workflow', args } };
    const shared = (automations: readonly string[]) => new AssistantToolError('invalid_input', 'Invalid request: other automations run this flow.',
      { serverCode: 'shared_flow', automations });

    it('asks for an ordinary card with confirm_shared, naming the automations, and saves nothing', async () => {
      const h = harness({ 'PUT /workflows/wf_1': shared(['Bug fixer', 'Feature builder']) });
      const result = await runPlanStep(event(step, { claims: ADMIN_CLAIMS }), h.deps);
      expect(result).toStrictEqual({ status: 'needs_approval', model_calls: 0, pending: {
        tool: 'update_workflow', args: confirmed, fingerprint: canonicalWriteFingerprint('update_workflow', confirmed),
        reason: 'Other automations run this flow (Bug fixer, Feature builder): approving saves it for all of them, each from its next run.',
      } });
      expect(h.calls.map((c) => c.call.body)).toStrictEqual([{ definition: SAMPLE_WORKFLOW, expected_revision: 2 }]);
    });

    it('saves the approved card with confirm_shared, the approved fingerprint reported', async () => {
      const h = harness({ 'PUT /workflows/wf_1': { workflow: { workflow_id: 'wf_1', revision: 3 } } });
      const approved = { tool: 'update_workflow', args: confirmed, fingerprint: canonicalWriteFingerprint('update_workflow', confirmed) };
      const result = await runPlanStep(event(step, { claims: ADMIN_CLAIMS, approved_pending: approved }), h.deps);
      expect(result).toMatchObject({ status: 'done', outputs: { workflow_id: 'wf_1' }, fingerprint: approved.fingerprint });
      expect(h.calls[0]?.call.body).toStrictEqual({ definition: SAMPLE_WORKFLOW, expected_revision: 2, confirm_shared: true });
    });

    it('fails a save already confirmed that is refused again, and any other refusal stays a failure', async () => {
      const approved = { tool: 'update_workflow', args: confirmed, fingerprint: canonicalWriteFingerprint('update_workflow', confirmed) };
      const again = harness({ 'PUT /workflows/wf_1': shared([]) });
      expect(await runPlanStep(event(step, { claims: ADMIN_CLAIMS, approved_pending: approved }), again.deps))
        .toMatchObject({ status: 'failed', error: 'Invalid request: other automations run this flow.' });
      const stale = harness({ 'PUT /workflows/wf_1': new AssistantToolError('invalid_input', 'Invalid request: stale.') });
      expect(await runPlanStep(event(step, { claims: ADMIN_CLAIMS }), stale.deps)).toMatchObject({ status: 'failed' });
    });
  });

  describe('how a failure may be retried (the conductor offers one retry: plan_execution.py _record_failed)', () => {
    const create = writeStep('create_project', { name: 'Ancillaries' });
    const tried = { tool: 'create_project', args: { name: 'Ancillaries' }, fingerprint: canonicalWriteFingerprint('create_project', { name: 'Ancillaries' }) };
    const expectFinalWithNoRetry = (result: unknown) => {
      expect(result).toMatchObject({ status: 'failed', final: true });
      expect(result).not.toHaveProperty('tried');
    };

    it('a write the API could not take (unavailable) carries the exact write it sent', async () => {
      const h = harness({ 'POST /projects': new AssistantToolError('unavailable', 'The projects service is unavailable.') });
      expect(await runPlanStep(event(create), h.deps)).toStrictEqual({ status: 'failed', error: 'The projects service is unavailable.', tried, model_calls: 0 });
    });

    it('a write that timed out or lost its connection carries it too', async () => {
      const h = harness({ 'POST /projects': new Error('socket hang up') });
      expect(await runPlanStep(event(create), h.deps)).toMatchObject({ status: 'failed', tried });
    });

    it.each(['invalid_input', 'not_permitted', 'not_found', 'too_large', 'not_configured'] as const)(
      'a write the API refused (%s) is final: the same write would be refused again', async (code) => {
        const h = harness({ 'POST /projects': new AssistantToolError(code, 'Refused.') });
        expectFinalWithNoRetry(await runPlanStep(event(create), h.deps));
      });

    it('a write its precondition refused before it was sent is final', async () => {
      const h = harness({ 'GET /integrations/app_reviews_ios/apps': { apps: [{ app_name: 'ExampleAir iOS', app_id: '1234567890' }] } });
      expectFinalWithNoRetry(await runPlanStep(event(connector, { claims: ADMIN_CLAIMS }), h.deps));
    });

    it('a failure a retry would meet again is final, with no write', async () => {
      const h = harness();
      const missing = writeStep('update_project', { project_id: '{{s1.project_id}}', description: 'x' }, { pack: 'project' });
      for (const answer of [
        await runPlanStep(event(writeStep('cancel_plan', { plan_id: PLAN })), h.deps),
        await runPlanStep(event(connector), h.deps),
        await runPlanStep(event(missing), h.deps),
        await runPlanStep({ plan_id: 'nope' }, h.deps),
      ]) expect(answer).toMatchObject({ status: 'failed', final: true });
    });

    it('a missing output says why no retry is offered (the 8.00.00 live plan ended on the bare sentence)', async () => {
      const missing = writeStep('build_prototype', { project_id: '{{s1.project_id}}', source_prfaq_id: '{{s5.document_id}}' }, { pack: 'project' });
      expect(await runPlanStep(event(missing), harness().deps)).toMatchObject({
        status: 'failed', final: true,
        error: 'An earlier step did not record s1.project_id, s5.document_id. A retry would read the same outputs, so none is offered.',
      });
    });

    it('a failure before the write was built (the model) carries neither: its retry runs as planned', async () => {
      const free = writeStep('create_project', { name: 'Ancillaries', description: '{{free}}' });
      const result = await runPlanStep(event(free), harness(CREATED).deps);
      expect(result).toMatchObject({ status: 'failed' });
      expect(result).not.toHaveProperty('final');
      expect(result).not.toHaveProperty('tried');
    });
  });

  it('refuses a plan control tool, an invalid event and a wait step', async () => {
    const h = harness();
    expect(await runPlanStep(event(writeStep('cancel_plan', { plan_id: PLAN })), h.deps)).toMatchObject({ status: 'failed' });
    expect(await runPlanStep({ plan_id: 'nope' }, h.deps)).toMatchObject({ status: 'failed', error: 'The plan step event is invalid.' });
    expect(await runPlanStep(event({ id: 's1', pack: 'scrapers', kind: 'wait', title: 'Wait', wait: { for: 'source_run', source: 's3_import', execution_id: 'x' } }), h.deps)).toMatchObject({ status: 'failed' });
  });
});

describe('think steps', () => {
  const think = { id: 's4', pack: 'insights', kind: 'think', title: 'Problems', think: { brief: 'Summarise the main problems.' }, produces: ['summary'] };

  it('offer only read tools of the step\u2019s pack and core, without web search or plan tools', () => {
    const tools = thinkTools({ catalogue: buildCatalogue(fakeDeps()) }, 'insights', false);
    expect(tools.every((tool) => ['insights', 'core'].includes(tool.pack))).toBe(true);
    expect(tools.map((tool) => tool.name).filter((name) => ['web_search', 'plan_lookup', 'create_project', 'get_source_run'].includes(name))).toStrictEqual([]);
  });

  it('never offer the user directory, even to an admin approver in the settings pack', () => {
    const tools = thinkTools({ catalogue: buildCatalogue(fakeDeps()) }, 'settings', true).map((tool) => tool.name);
    expect(tools).toContain('get_categories_config');
    expect(tools.filter((name) => ['list_users', 'get_user_access'].includes(name))).toStrictEqual([]);
  });

  it('answer a write the model attempts with an error and return the final text as the output', async () => {
    const toolUse: ConverseCommandOutput = { output: { message: { role: 'assistant', content: [{ toolUse: { toolUseId: 't1', name: 'create_project', input: { name: 'x' } } }] } }, stopReason: 'tool_use', $metadata: {}, metrics: undefined, usage: undefined };
    const h = harness({}, [toolUse, text('Late flights and refunds.')]);
    const result = await runPlanStep(event(think), h.deps);
    expect(result).toStrictEqual({ status: 'done', outputs: { summary: 'Late flights and refunds.' }, model_calls: 2 });
    expect(JSON.stringify(h.commands[1]?.input.messages)).toContain('not available in this step');
    expect(h.calls).toStrictEqual([]);
  });

  describe('search_feedback in a workspace (B slice 1): the approver\'s membership, checked when a tool first asks', () => {
    const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
    const searchUse: ConverseCommandOutput = { output: { message: { role: 'assistant', content: [{ toolUse: { toolUseId: 't1', name: 'search_feedback', input: { query: 'late' } } }] } }, stopReason: 'tool_use', $metadata: {}, metrics: undefined, usage: undefined };

    function searching(member: boolean | undefined) {
      const searched: unknown[] = [];
      const asked: unknown[] = [];
      const tools = fakeDeps({ 'GET /feedback/access': { all: true, categories: [], sources_all: true, sources: [], source_rule: 'all', sources_denied: [] } }, {
        searchFeedback: (_input, filters) => { searched.push(filters.workspace); return Promise.resolve({ items: [], formatted: 'none' }); },
      });
      const h = harness({}, [searchUse, text('Late flights.')]);
      const deps: PlanStepDeps = {
        ...h.deps, catalogue: buildCatalogue(tools),
        ...(member === undefined ? {} : {
          membership: {
            isMember: (ws: string, sub: string) => { asked.push([ws, sub]); return Promise.resolve(member); },
            isActive: () => Promise.resolve(true),
          },
        }),
      };
      return { searched, asked, deps, commands: h.commands };
    }

    it('reads a member\'s workspace', async () => {
      const s = searching(true);
      await runPlanStep(event(think, { claims: { ...USER_CLAIMS, 'voc:workspace': WS } }), s.deps);
      expect([s.asked, s.searched]).toStrictEqual([[[WS, 'sub-1']], [WS]]);
    });

    it('refuses a non-member, an admin too, and reads nothing', async () => {
      const s = searching(false);
      await runPlanStep(event(think, { claims: { ...ADMIN_CLAIMS, 'voc:workspace': WS } }), s.deps);
      expect(s.searched).toStrictEqual([]);
      expect(JSON.stringify(s.commands[1]?.input.messages)).toContain('not a member of this workspace');
    });

    it('refuses a named workspace when no membership can be checked', async () => {
      const s = searching(undefined);
      await runPlanStep(event(think, { claims: { ...USER_CLAIMS, 'voc:workspace': WS } }), s.deps);
      expect(s.searched).toStrictEqual([]);
    });

    it('makes no membership read in a step that reads nothing, so a failing read cannot fail it', async () => {
      const asked: unknown[] = [];
      const h = harness({}, [text('Summarised.')]);
      const throttled = () => { asked.push('asked'); return Promise.reject(new Error('throttled')); };
      const deps: PlanStepDeps = { ...h.deps, membership: { isMember: throttled, isActive: throttled } };
      const result = await runPlanStep(event(think, { claims: { ...USER_CLAIMS, 'voc:workspace': WS } }), deps);
      expect([result.status, asked]).toStrictEqual(['done', []]);
    });

    it('reads the deployment when the plan names no workspace, asking nobody', async () => {
      const s = searching(true);
      await runPlanStep(event(think), s.deps);
      expect([s.asked, s.searched]).toStrictEqual([[], [undefined]]);
    });
  });

  it('key the answer of a step without produces under the contract default the conductor stores', async () => {
    const undeclared = { id: 's1', pack: 'project', kind: 'think', title: 'Personas', think: { brief: 'Summarise the personas.' } };
    const result = await runPlanStep(event(undeclared), harness({}, [text('Two personas.')]).deps);
    expect(result).toStrictEqual({ status: 'done', outputs: { [THINK_DEFAULT_OUTPUT]: 'Two personas.' }, model_calls: 1 });
  });

  it('never sends a write tool spec to the model', async () => {
    const h = harness({}, [text('Done.')]);
    await runPlanStep(event(think), h.deps);
    const names = (h.commands[0]?.input.toolConfig?.tools ?? []).map((tool) => tool.toolSpec?.name);
    expect(names).toContain('list_feedback');
    expect(names.filter((name) => ['create_project', 'set_feedback_category', 'propose_plan'].includes(name ?? ''))).toStrictEqual([]);
  });

  it('run on Haiku 5.5 when the conductor\u2019s approver claims carry the e2e group, else on the resolved model', async () => {
    const e2e = harness({}, [text('Done.')]);
    await runPlanStep(event(think, { claims: { ...USER_CLAIMS, 'cognito:groups': 'users,e2e' } }), e2e.deps);
    expect(e2e.commands[0]?.input.modelId).toBe('global.anthropic.claude-haiku-5-5');
    const regular = harness({}, [text('Done.')]);
    await runPlanStep(event(think), regular.deps);
    expect(regular.commands[0]?.input.modelId).toBe(FIXTURE_MODEL_ID);
  });
});
