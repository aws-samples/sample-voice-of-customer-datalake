/**
 * voc-workspace-delete in SSM Parameter Store (8.00.00, W7d; workspace-delete-parameters.ts): it lists each of a
 * workspace's own engineering segments by its exact path, deletes only under them (and one workspace's plugin
 * credentials), and an explicit Deny with `NotResource` refuses every other parameter delete, so it never deletes the
 * deployment's own parameters; only with -c engineeringWorkspace (default's delete) do the deployment's two
 * engineering paths stay deletable, whole.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { IamAnyPolicySchema, RawIamStatementSchema } from '../test-support/iam-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { findWorkerFunction } from '../test-support/worker-function';
import { byCodeUnit } from '../utils/compare';
import { WORKSPACE_HARD_DELETE_CONTEXT } from '../utils/workspace-hard-delete';

const ONE = `ws_${'?'.repeat(26)}`;
const SCOPE_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';
const SEGMENTS = [`voc/engineering/ws/${ONE}`, `voc/engineering-token/ws/${ONE}`, `voc/engineering-kiro/ws/${ONE}`];
const PLUGIN_CREDENTIALS = `voc/ws/${ONE}/credentials`;
const RawPolicySchema = z.object({ Type: IamAnyPolicySchema.shape.Type, Properties: z.object({
  Roles: z.array(z.unknown()).optional(), PolicyDocument: z.object({ Statement: z.array(RawIamStatementSchema) }) }) });
type RawStatement = z.infer<typeof RawIamStatementSchema>;

/** Every statement of the delete role's policies, raw (`NotResource` kept). */
function deleteRoleStatements(template: Template): RawStatement[] {
  const role = String(findWorkerFunction(template, 'voc-workspace-delete-').Role['Fn::GetAtt'][0]);
  return [...Object.values(template.findResources('AWS::IAM::Policy')),
    ...Object.values(template.findResources('AWS::IAM::ManagedPolicy'))]
    .map((resource) => RawPolicySchema.parse(resource).Properties)
    .filter((properties) => (properties.Roles ?? []).some((attached) => JSON.stringify(attached) === JSON.stringify({ Ref: role })))
    .flatMap((properties) => properties.PolicyDocument.Statement);
}

/** The parameter names (after `:parameter/`) a statement's `Resource` or `NotResource` lists, sorted. */
function parametersOf(value: unknown): string[] {
  return [...JSON.stringify(value ?? null).matchAll(/:parameter\/([^"]+)/g)].map((match) => match[1] ?? '')
    .sort(byCodeUnit);
}

/** The parameters the role's Allows grant `action` on. */
function allowed(statements: RawStatement[], action: string): string[] {
  return statements.filter((s) => (s.Effect ?? 'Allow') === 'Allow' && [s.Action ?? []].flat().includes(action))
    .flatMap((s) => parametersOf(s.Resource)).sort(byCodeUnit);
}

describe.each([
  ['with the engineering agents', {}, []],
  ['with the engineering agents and -c engineeringWorkspace', { engineeringWorkspace: SCOPE_ID },
    ['voc/engineering-token/*', 'voc/engineering/*']],
])('the delete job %s', { timeout: SYNTH_TIMEOUT_MS }, (_name, extra, deploymentPaths) => {
  let statements: RawStatement[];
  beforeAll(() => {
    statements = deleteRoleStatements(synthProcessingTemplate({ withIndexes: true,
      context: { [WORKSPACE_HARD_DELETE_CONTEXT]: true, engineeringAgents: true, ...extra } }));
  }, SYNTH_TIMEOUT_MS);

  it('lists one workspace\'s plugin credentials and each of its own engineering segments by their exact paths', () => {
    expect(allowed(statements, 'ssm:GetParametersByPath')).toStrictEqual([PLUGIN_CREDENTIALS, ...SEGMENTS].sort(byCodeUnit));
  });

  it('deletes under those segments only, the deployment\'s two paths whole only for default\'s delete', () => {
    expect(allowed(statements, 'ssm:DeleteParameters')).toStrictEqual(
      [`${PLUGIN_CREDENTIALS}/*`, ...SEGMENTS.map((path) => `${path}/*`), ...deploymentPaths].sort(byCodeUnit));
  });

  it('denies every other parameter delete with NotResource: exactly what it is allowed to delete', () => {
    const denies = statements.filter((s) => s.Effect === 'Deny' && [s.Action ?? []].flat().some((a) => a.startsWith('ssm:Delete')));
    expect(denies.map((s) => [[s.Action ?? []].flat().sort(byCodeUnit), s.Resource])).toStrictEqual([
      [['ssm:DeleteParameter', 'ssm:DeleteParameters'], undefined]]);
    expect(parametersOf(denies[0]?.NotResource)).toStrictEqual(allowed(statements, 'ssm:DeleteParameters'));
  });

  it('never names the deployment\'s Kiro key, and reads no parameter', () => {
    expect(JSON.stringify(statements)).not.toContain('parameter/voc/engineering-kiro/api-key');
    expect(statements.flatMap((s) => [s.Action ?? []].flat()).filter((a) => /^ssm:GetParameters?$/.test(a)))
      .toStrictEqual([]);
  });
});
