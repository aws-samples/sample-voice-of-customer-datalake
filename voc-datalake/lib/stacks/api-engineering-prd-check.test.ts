/**
 * The Agents API's check of a PRD's project (api-engineering-prd-check.ts): nothing with the engineering agents off; with
 * them (the default) one GetItem on voc-projects, held to the deployment's `PROJECT#*` partitions and to the
 * attributes the check projects, and the table named to the Lambda. No workspace partition, claim, write or Query.
 */
import * as fs from 'fs';
import * as path from 'path';

import { describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { apiTemplateEngineeringOff, rolePermissionsOf, serviceEnvironment, synthApiTemplate } from '../test-support/api-stack-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { PRD_PROJECT_ATTRIBUTES, PRD_PROJECT_PARTITIONS } from './api-engineering-prd-check';

// (synthApiTemplate records the dependency stack, which holds the role's VocCoreStack policies)
const on = (): Template => synthApiTemplate({ engineeringAgents: true });
// (8.00.00: with the role's VocCoreStack policies, where the check is: api-core-policies.ts)
const projectStatements = (template: Template) =>
  rolePermissionsOf(template, 'AgentsLambdaRole').filter((statement) => /Projects/.test(statement.resource));

describe('the PRD check\'s grant on the agents API', { timeout: SYNTH_TIMEOUT_MS }, () => {
  it('is off with the module off: no statement on voc-projects and no PROJECTS_TABLE', () => {
    expect(projectStatements(apiTemplateEngineeringOff())).toStrictEqual([]);
    expect(serviceEnvironment(apiTemplateEngineeringOff(), 'voc-agents-api').PROJECTS_TABLE).toBeUndefined();
  });

  it('reads the run scope\'s project META only (the deployment\'s or one workspace id\'s), projected, with the module on', () => {
    expect(projectStatements(on()).map((statement) => [statement.actions, statement.condition])).toStrictEqual([[
      ['dynamodb:GetItem'], {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...PRD_PROJECT_PARTITIONS] },
        Null: { 'dynamodb:LeadingKeys': 'false', 'dynamodb:Attributes': 'false' },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...PRD_PROJECT_ATTRIBUTES] },
        StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      }]]);
    // (8.00.00: a workspace's run checks its own project, lambda/shared/engineering_prd.py)
    expect(PRD_PROJECT_PARTITIONS).toStrictEqual(['PROJECT#*', `WS#ws_${'?'.repeat(26)}#PROJECT#*`]);
    expect(JSON.stringify(serviceEnvironment(on(), 'voc-agents-api').PROJECTS_TABLE)).toMatch(/Projects/);
  });

  it('holds the attributes the check projects', () => {
    // (shared/project_writes.py project_live, which agents_handler.py _require_deployment_prd calls)
    const writes = fs.readFileSync(path.join(__dirname, '../../lambda/shared/project_writes.py'), 'utf8');
    expect(writes).toMatch(/^LIVE_PROJECTION: Final = 'pk, sk, #status, #deleting'$/m);
    expect(writes).toContain("ExpressionAttributeNames={'#status': 'status', '#deleting': PROJECT_DELETION_ATTRIBUTE}");
    expect(writes).toMatch(/^PROJECT_DELETION_ATTRIBUTE = 'deletion_started_at'$/m);
    expect([...PRD_PROJECT_ATTRIBUTES]).toStrictEqual(['deletion_started_at', 'pk', 'sk', 'status']);
  });
});
