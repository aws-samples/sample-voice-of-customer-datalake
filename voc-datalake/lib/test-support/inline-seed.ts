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
import { type IamStatement, policyStatementsUnder, statementActions } from './iam-statements';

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

/** A backfill mark's seed (creation-seed-grants.ts createBornMarkSeed): a seed's properties and the mark's. */
const MarkSeedSchema = z.object({
  Properties: z.object({
    ServiceToken: z.unknown(), TableName: z.unknown(), Release: z.string(), DataTableName: z.unknown().optional(),
    MarkPk: z.string(), MarkSk: z.string(), Flags: z.array(z.string()).optional(),
  }).strict(),
});

/** What a mark seed names besides its table: the mark's key, its flags and the data table's logical id. */
export interface ExpectedMark {
  readonly markPk: string;
  readonly markSk: string;
  readonly flags?: readonly string[];
  readonly dataTableId?: string;
}

/** `template` holds exactly one mark seed of `type`, writing `tableId`, this release, and `mark`, nothing more. */
export function expectOneMarkSeed(template: Template, type: string, tableId: string, mark: ExpectedMark): void {
  const seeds = Object.values(template.findResources(type)).map((resource) => MarkSeedSchema.parse(resource));
  expect(seeds).toHaveLength(1);
  const properties = seeds[0]?.Properties;
  expect(properties === undefined ? undefined : {
    TableName: properties.TableName, Release: properties.Release, DataTableName: properties.DataTableName,
    MarkPk: properties.MarkPk, MarkSk: properties.MarkSk, Flags: properties.Flags,
  }).toStrictEqual({
    TableName: { Ref: tableId }, Release: appVersion(),
    DataTableName: mark.dataTableId === undefined ? undefined : { Ref: mark.dataTableId },
    MarkPk: mark.markPk, MarkSk: mark.markSk, Flags: mark.flags === undefined ? undefined : [...mark.flags],
  });
}

/** A file of the repository (voc-datalake/), read as UTF-8 text. */
export const repoFile = (...parts: string[]): string => readFileSync(join(__dirname, '..', '..', ...parts), 'utf-8');

/** Every action a creation seed's role may take (creation-seed-grants.ts createCreationSeed) but its logs: the two
 * describes, its one PutItem and the table key's write-only grant, Decrypt among them. */
export const CREATION_SEED_ACTIONS: readonly string[] = [
  'cloudformation:DescribeStacks', 'dynamodb:DescribeTable', 'dynamodb:PutItem', 'kms:Decrypt', 'kms:Encrypt',
  'kms:GenerateDataKey', 'kms:GenerateDataKeyWithoutPlaintext', 'kms:ReEncryptFrom', 'kms:ReEncryptTo',
];

/** The actions `statements` allow but `logs:` ones, sorted. */
export function allowedSeedActions(statements: readonly IamStatement[]): string[] {
  return statements.filter((statement) => statement.Effect === 'Allow').flatMap((statement) => statementActions(statement))
    .filter((action) => !action.startsWith('logs:')).sort(byCodeUnit);
}

/** Of `statements`, the Allows whose actions include `action`. */
export function allowingAction(statements: readonly IamStatement[], action: string): IamStatement[] {
  return statements.filter((statement) => statement.Effect === 'Allow' && statementActions(statement).includes(action));
}

/** The seed's functions (logical ids starting with `idPrefix`) are one: the shared born-mark handler
 *  (lambda/custom_resources/born_mark.py), inline, within the inline ceiling (4,096 characters). */
export function expectInlineBornMark(template: Template, idPrefix: string): void {
  const source = repoFile('lambda', 'custom_resources', 'born_mark.py');
  expect(inlineFunctions(template, idPrefix).map((fn) => [fn.Code.ZipFile, fn.Handler]))
    .toStrictEqual([[source, 'index.handler']]);
  expect(source.length).toBeLessThanOrEqual(4096);
}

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
  return policyStatementsUnder(template, 'AWS::IAM::Policy', idPrefix);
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
