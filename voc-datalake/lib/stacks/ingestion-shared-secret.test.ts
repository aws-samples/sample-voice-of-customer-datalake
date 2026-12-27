/**
 * VocIngestionStack's shared plugin-credentials secret and its ingestor roles (8.00.00, G149/G151;
 * lib/stacks/ingestion-roles.ts):
 *
 *   - every plugin's ingestor runs as a role of its own (no shared `IngestionLambdaRole`), so IAM keeps each plugin to
 *     its own credentials parameter;
 *   - on a deployment NOT on workspaces (an existing one before its migration) the shared secret serves the
 *     deployment-wide run: every ingestor is told its ARN and may GetSecretValue it, and its removal policy is the
 *     data's (`-c protectData`), so the cut-over that later removes it leaves it in the account;
 *   - on workspaces (`-c workspacesNative=true`) it is retired: no ingestor is told its ARN, no role holds any Secrets
 *     Manager action, and the same resource stays, its ARN exported, one release for the deployed stacks that import
 *     it.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { IamStatementSchema } from '../test-support/iam-statements';
import { synthIngestionTemplate } from '../test-support/ingestion-stack-fixture';
import { itemAt } from '../test-support/guards';

/** An unscheduled plain plugin beside two scheduled ones: before 8.00.00 such a plugin ran on the shared role. */
const PLUGINS = ['webscraper', 'app_reviews_ios', 's3_import'];

const IngestorSchema = z.object({
  Properties: z.object({
    Role: z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.literal('Arn')]) }),
    Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }),
  }),
});
const PolicySchema = z.object({
  Properties: z.object({ PolicyDocument: z.object({ Statement: z.array(IamStatementSchema) }) }),
});
const SecretSchema = z.object({ DeletionPolicy: z.string().optional() });

function ingestors(template: Template): z.infer<typeof IngestorSchema>['Properties'][] {
  return Object.entries(template.findResources('AWS::Lambda::Function'))
    .filter(([id]) => id.startsWith('Ingestor'))
    .map(([, resource]) => IngestorSchema.parse(resource).Properties);
}

/** Every Allow action any IAM policy of the template holds. */
function allowedActions(template: Template): string[] {
  return Object.values(template.findResources('AWS::IAM::Policy')).flatMap((resource) => PolicySchema.parse(resource)
    .Properties.PolicyDocument.Statement.filter((statement) => statement.Effect !== 'Deny')
    .flatMap((statement) => [statement.Action].flat()));
}

function sharedSecret(template: Template): z.infer<typeof SecretSchema> {
  const found = Object.entries(template.findResources('AWS::SecretsManager::Secret'))
    .filter(([id]) => id.startsWith('VocApiSecrets'));
  expect(found).toHaveLength(1);
  return SecretSchema.parse(itemAt(found, 0)[1]);
}

describe('VocIngestionStack ingestor roles (G149)', () => {
  let template: Template;
  beforeAll(() => { template = synthIngestionTemplate(PLUGINS); });

  it('runs every plugin\'s ingestor as a role of its own: no two ingestors share one', () => {
    const roles = ingestors(template).map((fn) => fn.Role['Fn::GetAtt'][0]);
    expect(roles).toHaveLength(PLUGINS.length);
    expect(new Set(roles).size).toBe(PLUGINS.length);
    expect(roles.every((role) => role.startsWith('IngestorRole'))).toBe(true);
    expect(Object.keys(template.findResources('AWS::IAM::Role')).filter((id) => id.startsWith('IngestionLambdaRole')))
      .toStrictEqual([]);
  });
});

describe('VocIngestionStack shared secret, NOT on workspaces (an existing deployment before its migration)', () => {
  let template: Template;
  beforeAll(() => { template = synthIngestionTemplate(PLUGINS); });

  it('tells every ingestor its ARN and lets every ingestor role read it', () => {
    for (const fn of ingestors(template)) {
      expect(fn.Environment.Variables['SECRETS_ARN']).toStrictEqual({ Ref: expect.stringMatching(/^VocApiSecrets/) });
    }
    expect(allowedActions(template).filter((action) => action === 'secretsmanager:GetSecretValue'))
      .toHaveLength(PLUGINS.length);
  });

  it('keeps it on a stack delete under protectData (the default), and deletes it with -c protectData=false', () => {
    expect(sharedSecret(template).DeletionPolicy).toBe('RetainExceptOnCreate');
    expect(sharedSecret(synthIngestionTemplate(PLUGINS, { protectData: false })).DeletionPolicy).toBe('Delete');
  });
});

describe('VocIngestionStack shared secret, on workspaces: retired (8.00.00, G151)', () => {
  let template: Template;
  beforeAll(() => { template = synthIngestionTemplate(PLUGINS, { workspacesNative: 'true' }); });

  it('tells no ingestor its ARN', () => {
    for (const fn of ingestors(template)) expect(fn.Environment.Variables).not.toHaveProperty('SECRETS_ARN');
  });

  it('grants no role any Secrets Manager action', () => {
    expect(allowedActions(template).filter((action) => action.startsWith('secretsmanager:'))).toStrictEqual([]);
  });

  it('keeps the same resource one release, its ARN exported for the deployed stacks that import it', () => {
    expect(sharedSecret(template).DeletionPolicy).toBe('RetainExceptOnCreate');
    const exports = JSON.stringify(template.toJSON()['Outputs'] ?? {});
    expect(exports).toMatch(/ExportsOutputRefVocApiSecrets/);
  });
});
