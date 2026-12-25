/**
 * voc-workspace-delete and a workspace's own Kiro API key (8.00.00, W5b; lambda/jobs/workspace_delete/sweeps.py
 * `own_kiro_key`): with a role on Kiro the job is told the key's parameter and may delete one workspace id's own key,
 * `…/engineering-kiro/ws/<one id>/api-key`, with `ssm:DeleteParameters` alone, never the deployment's key and never a
 * read; on a native deployment it is told nothing of it and reaches no Kiro parameter.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { findWorkerFunction } from '../test-support/worker-function';
import { WORKSPACE_HARD_DELETE_CONTEXT } from '../utils/workspace-hard-delete';

const WORKSPACE_KEY = `voc/engineering-kiro/ws/ws_${'?'.repeat(26)}/api-key`;

/** Every policy document attached to the delete job's role, serialized. */
function deleteRolePolicies(template: Template): string[] {
  const role = String(findWorkerFunction(template, 'voc-workspace-delete-').Role['Fn::GetAtt'][0]);
  return [...Object.values(template.findResources('AWS::IAM::Policy')),
    ...Object.values(template.findResources('AWS::IAM::ManagedPolicy'))]
    .filter((policy) => JSON.stringify(policy.Properties?.Roles ?? []).includes(role))
    .map((policy) => JSON.stringify(policy.Properties?.PolicyDocument));
}

describe.each([
  ['with a role on Kiro', 'kiro:fixer', true],
  ['on a native deployment', 'native', false],
])('the delete job %s', { timeout: SYNTH_TIMEOUT_MS }, (_name, harness, onKiro) => {
  let template: Template;
  beforeAll(() => {
    template = synthProcessingTemplate({ withIndexes: true, context: {
      [WORKSPACE_HARD_DELETE_CONTEXT]: true, engineeringAgents: true, engineeringHarness: harness } });
  }, SYNTH_TIMEOUT_MS);

  it('is told the Kiro key\'s parameter only with a role on Kiro', () => {
    const variables = findWorkerFunction(template, 'voc-workspace-delete-').Environment.Variables;
    expect(variables.ENGINEERING_KIRO_KEY_PARAMETER).toBe(onKiro ? '/voc/engineering-kiro/api-key' : undefined);
  });

  it('may delete one workspace id\'s own Kiro key, never the deployment\'s, and never read one', () => {
    const text = deleteRolePolicies(template).join('\n');
    expect(text.includes(WORKSPACE_KEY)).toBe(onKiro);
    expect(text).not.toContain('parameter/voc/engineering-kiro/api-key');
    expect(text).not.toContain('parameter/voc/engineering-kiro/*');
  });
});
