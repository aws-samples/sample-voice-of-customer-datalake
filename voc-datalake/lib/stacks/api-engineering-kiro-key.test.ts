/**
 * The Kiro API key's store, the agents API's side (7.615.00; the models note, section 6 and test 2; voc-lead's 21:53:
 * 7.53.00's SSM parameter, decision 19): the API's role may put and delete exactly `/[<prefix>-]voc/engineering-kiro/api-key`,
 * encrypting through SSM for it alone, in a managed policy of its own that the role attaches (its inline policy is at
 * IAM's size), and never read it (no `ssm:GetParameter` on it anywhere in the API stack); no Secrets Manager. The
 * function is told the parameter's name.
 */
import { describe, expect, it } from 'vitest';
import { z } from 'zod';
import type { Template } from 'aws-cdk-lib/assertions';

import { functionRoleId } from '../test-support/engineering-template';
import { synthApiTemplate } from '../test-support/api-stack-template';
import { coreTemplateOf, corePolicyIdsOf } from '../test-support/core-held-policies';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

let synthesized: Template | undefined;
/** The API stack with the engineering agents on (the agents API's engineering grants come with them). */
const template = (): Template => (synthesized ??= synthApiTemplate({ engineeringAgents: true }));

/** The logical id of the agents API's function. */
function agentsApiId(found: Template): string {
  const [id] = Object.keys(found.findResources('AWS::Lambda::Function')).filter((name) => name.startsWith('AgentsApi'));
  if (id === undefined) throw new Error('no AgentsApi function in the API stack');
  return id;
}

const PARAMETER = 'parameter/voc/engineering-kiro/api-key';
/** (8.00.00, W5b) A workspace's own key, one id's exact shape (lambda/shared/engineering_parameters.py). */
const WORKSPACE_PARAMETER = `parameter/voc/engineering-kiro/ws/ws_${'?'.repeat(26)}/api-key`;

const StatementSchema = z.looseObject({
  Sid: z.string().optional(), Action: z.unknown(), Resource: z.unknown(), Condition: z.unknown().optional(),
});
const PolicySchema = z.object({ Properties: z.object({ PolicyDocument: z.object({ Statement: z.array(StatementSchema) }) }) });
type Statement = z.infer<typeof StatementSchema>;

/** The key's managed policy, VocCoreStack's since 8.00.00 (the fixture's dependency stack: api-core-policies.ts): its
 *  statements and the roles of the API stack that attach it (their logical ids). */
function keyPolicy(found: Template): { statements: Statement[]; attachedBy: string[] } {
  const [entry] = Object.entries(coreTemplateOf(found).findResources('AWS::IAM::ManagedPolicy'))
    .filter(([id]) => id.startsWith('AgentsApiKiroKeyWrites'));
  const statements = entry === undefined ? [] : PolicySchema.parse(entry[1]).Properties.PolicyDocument.Statement;
  const attachedBy = Object.keys(found.findResources('AWS::IAM::Role'))
    .filter((id) => entry !== undefined && corePolicyIdsOf(found, id).includes(entry[0]));
  return { statements, attachedBy };
}

describe("the Kiro API key's store (the agents API)", () => {
  it('may put and delete the one parameter, encrypting through SSM for it alone, in a policy only the agents API attaches', () => {
    const { statements, attachedBy } = keyPolicy(template());
    const writes = statements.find((statement) => statement.Sid === 'KiroApiKeyWrites');
    const key = statements.find((statement) => statement.Sid === 'KiroApiKeyWritesKey');
    const viaService = JSON.stringify(key?.Condition ?? null).includes('"kms:ViaService":"ssm.us-east-1.amazonaws.com"');
    expect([writes?.Action, JSON.stringify(writes?.Resource ?? null).includes(PARAMETER), key?.Action,
      JSON.stringify(key?.Condition ?? null).includes(PARAMETER), viaService, attachedBy]).toStrictEqual([
      ['ssm:PutParameter', 'ssm:DeleteParameter'], true, ['kms:Encrypt', 'kms:GenerateDataKey'], true, true,
      [functionRoleId(template(), agentsApiId(template()))]]);
  }, SYNTH_TIMEOUT_MS);

  it("may put and delete a workspace's own key too, one id's shape, never any other parameter of the path (8.00.00, W5b)", () => {
    const { statements } = keyPolicy(template());
    const writes = statements.find((statement) => statement.Sid === 'KiroApiKeyWrites');
    const key = statements.find((statement) => statement.Sid === 'KiroApiKeyWritesKey');
    const named = (value: unknown) => JSON.stringify(value ?? null).match(/parameter\/[^"]*/g) ?? [];
    expect([named(writes?.Resource), named(key?.Condition)]).toStrictEqual([[PARAMETER, WORKSPACE_PARAMETER],
      [PARAMETER, WORKSPACE_PARAMETER]]);
  }, SYNTH_TIMEOUT_MS);

  it('never reads the key: no ssm:GetParameter on it, nor any Secrets Manager action, in the whole API stack or the policies VocCoreStack holds for it', () => {
    const documents = [...Object.values(template().findResources('AWS::IAM::Policy')),
      ...Object.values(template().findResources('AWS::IAM::ManagedPolicy')),
      ...Object.values(coreTemplateOf(template()).findResources('AWS::IAM::ManagedPolicy'))]
      .flatMap((policy) => PolicySchema.parse(policy).Properties.PolicyDocument.Statement);
    const readers = documents.filter((statement) => JSON.stringify(statement.Resource ?? null).includes('engineering-kiro')
      && [statement.Action].flat().some((action) => /^ssm:(Get|\*)|^secretsmanager:/.test(String(action))));
    expect(readers).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it("tells the function the parameter's name", () => {
    const fn = template().findResources('AWS::Lambda::Function')[agentsApiId(template())];
    expect(fn?.Properties?.Environment?.Variables?.ENGINEERING_KIRO_KEY_PARAMETER).toBe('/voc/engineering-kiro/api-key');
  }, SYNTH_TIMEOUT_MS);
});
