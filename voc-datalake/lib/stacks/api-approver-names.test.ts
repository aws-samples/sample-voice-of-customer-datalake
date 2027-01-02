/**
 * The knowledge routes' approver names on the Agents API (the KB-1 P3, api-approver-names.ts grantApproverNames,
 * lambda/shared/person_names.py): nothing with -c engineeringAgents=false; with the agents (the default) `cognito-idp:ListUsers` alone, on
 * the deployment's one user pool, with the pool named to the Lambda as `APPROVER_NAMES_USER_POOL_ID` (never a second
 * Cognito action, never another resource).
 */
import { describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import {
  apiStackTemplate, apiTemplateEngineeringOff, buildApiStack, rolePermissionsOf, serviceEnvironment,
} from '../test-support/api-stack-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

let cached: Template | undefined;
const on = (): Template => {
  cached ??= apiStackTemplate(buildApiStack({ engineeringAgents: true }));
  return cached;
};
// (8.00.00: in the role's VocCoreStack policy, api-core-policies.ts, read with its inline one)
const cognitoStatements = (template: Template) =>
  rolePermissionsOf(template, 'AgentsLambdaRole').filter((statement) =>
    statement.actions.some((action) => action.startsWith('cognito-idp:')));

describe('the approver names\' grant on the agents API', { timeout: SYNTH_TIMEOUT_MS }, () => {
  it('is off with the module off: no Cognito statement and no pool named', () => {
    expect(cognitoStatements(apiTemplateEngineeringOff())).toStrictEqual([]);
    expect(serviceEnvironment(apiTemplateEngineeringOff(), 'voc-agents-api').APPROVER_NAMES_USER_POOL_ID).toBeUndefined();
  });

  it('lists the one pool\'s users and nothing else of Cognito, with the engineering module on', () => {
    const statements = cognitoStatements(on());
    expect(statements.map((statement) => [statement.actions, statement.condition])).toStrictEqual([
      [['cognito-idp:ListUsers'], undefined]]);
    expect(statements[0]?.resource).toMatch(/UserPool/);
    expect(JSON.stringify(serviceEnvironment(on(), 'voc-agents-api').APPROVER_NAMES_USER_POOL_ID)).toMatch(/UserPool/);
  });
});
