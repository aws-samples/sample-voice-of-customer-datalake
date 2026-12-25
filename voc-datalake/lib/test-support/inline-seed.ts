/**
 * What the specs of a deploy-time seed with an inline Python handler (core-auth.ts createInlineSeed) share: a file of
 * the repository read as text, the inline functions of a template whose logical id starts with a prefix, the seed
 * resource itself, and for a seed of voc-aggregates its role's statements, the table's and its key's ids, the key-only
 * check and the audit-row guard's non-writer Deny.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import type { Template } from 'aws-cdk-lib/assertions';
import { expect } from 'vitest';
import { z } from 'zod';

import { AUDIT_DENY_WRITE_SID } from '../utils/audit-row-guard';
import { byCodeUnit } from '../utils/compare';
import { appVersion } from '../utils/connector-version';
import { IamPolicySchema, type IamStatement, statementActions } from './iam-statements';

const InlineFunctionSchema = z.object({
  Properties: z.object({ Code: z.object({ ZipFile: z.string().optional() }), Handler: z.string() }),
});

/** A seed resource: its provider, the table it writes and the release that wrote it, nothing more. */
const SeedSchema = z.object({
  Properties: z.object({ ServiceToken: z.unknown(), TableName: z.unknown(), Release: z.string() }).strict(),
});

/** `template` holds exactly one seed of the custom resource `type`, naming the table `tableId` and this release. */
export function expectOneSeed(template: Template, type: string, tableId: string): void {
  const seeds = Object.values(template.findResources(type)).map((resource) => SeedSchema.parse(resource));
  expect(seeds).toHaveLength(1);
  expect(seeds[0]?.Properties.TableName).toStrictEqual({ Ref: tableId });
  expect(seeds[0]?.Properties.Release).toBe(appVersion());
}

/** A file of the repository (voc-datalake/), read as UTF-8 text. */
export const repoFile = (...parts: string[]): string => readFileSync(join(__dirname, '..', '..', ...parts), 'utf-8');

/** The properties of every `AWS::Lambda::Function` of `template` whose logical id starts with `idPrefix`. */
export function inlineFunctions(template: Template, idPrefix: string): z.infer<typeof InlineFunctionSchema>['Properties'][] {
  return Object.entries(template.findResources('AWS::Lambda::Function'))
    .filter(([id]) => id.startsWith(idPrefix))
    .map(([, resource]) => InlineFunctionSchema.parse(resource).Properties);
}

const EncryptedTableSchema = z.object({ Properties: z.object({ SSESpecification: z.object({
  KMSMasterKeyId: z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.literal('Arn')]) }),
}) }) });

/** The logical id of `template`'s one voc-aggregates table (the core stack's). */
export function aggregatesTableId(template: Template): string {
  const ids = Object.keys(template.findResources('AWS::DynamoDB::Table')).filter((id) => id.startsWith('AggregatesTable'));
  expect(ids).toHaveLength(1);
  return ids[0] ?? '';
}

/** The logical id of the key that encrypts voc-aggregates. */
function aggregatesTableKeyId(template: Template): string {
  const table = EncryptedTableSchema.parse(template.findResources('AWS::DynamoDB::Table')[aggregatesTableId(template)]);
  return table.Properties.SSESpecification.KMSMasterKeyId['Fn::GetAtt'][0];
}

/** Every statement of the `AWS::IAM::Policy` resources whose logical id starts with `idPrefix` (a seed's role). */
export function policyStatements(template: Template, idPrefix: string): IamStatement[] {
  return Object.entries(template.findResources('AWS::IAM::Policy'))
    .filter(([id]) => id.startsWith(idPrefix))
    .flatMap(([, resource]) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement);
}

/** Of `statements`, the Allows that name a `kms:` action are some, each on the aggregates table's key alone. */
export function expectAggregatesKeyOnly(template: Template, statements: readonly IamStatement[]): void {
  const keyId = aggregatesTableKeyId(template);
  const onKeys = statements.filter((statement) => statement.Effect === 'Allow'
    && statementActions(statement).some((action) => action.startsWith('kms:')));
  expect(onKeys.length).toBeGreaterThan(0);
  for (const statement of onKeys) {
    expect(statement.Resource).toStrictEqual({ 'Fn::GetAtt': [keyId, 'Arn'] });
  }
}

/** `statements` deny one thing, the audit-row guard's non-writer Deny of voc-aggregates' writes; that Deny. */
export function expectNonWriterAuditDeny(template: Template, statements: readonly IamStatement[]): IamStatement | undefined {
  const denies = statements.filter((statement) => statement.Effect === 'Deny');
  expect(denies.map((statement) => statement.Sid)).toStrictEqual([AUDIT_DENY_WRITE_SID]);
  expect(statementActions(denies[0] ?? { Action: [], Resource: undefined }).sort(byCodeUnit)).toStrictEqual(
    ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem']);
  expect(denies[0]?.Resource).toStrictEqual({ 'Fn::GetAtt': [aggregatesTableId(template), 'Arn'] });
  return denies[0];
}
