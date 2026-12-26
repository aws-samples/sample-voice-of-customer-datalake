/**
 * voc-workspace-delete and a workspace's own Kiro API key (8.00.00, W5b; since W7d lambda/jobs/workspace_delete/
 * sweeps.py `own_segments`): with a role on Kiro or on a native deployment (a key stored while a role ran on Kiro
 * outlives a switch of the harness) the job is told the key's parameter and may list and delete one workspace id's own
 * Kiro segment, `…/engineering-kiro/ws/<one id>/…`, never the deployment's key and never a read of a value.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { findWorkerFunction } from '../test-support/worker-function';
import { WORKSPACE_HARD_DELETE_CONTEXT } from '../utils/workspace-hard-delete';

const WORKSPACE_SEGMENT = `voc/engineering-kiro/ws/ws_${'?'.repeat(26)}`;

/** Every policy document attached to the delete job's role, serialized. */
function deleteRolePolicies(template: Template): string[] {
  const role = String(findWorkerFunction(template, 'voc-workspace-delete-').Role['Fn::GetAtt'][0]);
  return [...Object.values(template.findResources('AWS::IAM::Policy')),
    ...Object.values(template.findResources('AWS::IAM::ManagedPolicy'))]
    .filter((policy) => JSON.stringify(policy.Properties?.Roles ?? []).includes(role))
    .map((policy) => JSON.stringify(policy.Properties?.PolicyDocument));
}

describe.each([
  ['with a role on Kiro', 'kiro:fixer'],
  ['on a native deployment', 'native'],
])('the delete job %s', { timeout: SYNTH_TIMEOUT_MS }, (_name, harness) => {
  let template: Template;
  beforeAll(() => {
    template = synthProcessingTemplate({ withIndexes: true, context: {
      [WORKSPACE_HARD_DELETE_CONTEXT]: true, engineeringAgents: true, engineeringHarness: harness } });
  }, SYNTH_TIMEOUT_MS);

  it('is told the Kiro key\'s parameter whatever the harness (W7d)', () => {
    const variables = findWorkerFunction(template, 'voc-workspace-delete-').Environment.Variables;
    expect(variables.ENGINEERING_KIRO_KEY_PARAMETER).toBe('/voc/engineering-kiro/api-key');
  });

  it('may list and delete one workspace id\'s own Kiro segment, never the deployment\'s key', () => {
    const text = deleteRolePolicies(template).join('\n');
    expect([text.includes(`${WORKSPACE_SEGMENT}"`), text.includes(`${WORKSPACE_SEGMENT}/*`)]).toStrictEqual([true, true]);
    expect(text).not.toContain('parameter/voc/engineering-kiro/api-key');
    expect(text).not.toContain('parameter/voc/engineering-kiro/*');
  });
});
