/**
 * Rows that are not audit rows yet have ONE writer (8.00.00, TENETS.md tenet 6): every other role or customer-managed
 * policy that holds a write reaching such a row's partition gets an explicit Deny of every write there, pinned by
 * `dynamodb:LeadingKeys`, so a later broad grant cannot reopen it.
 *
 * Today one row: the model check's, voc-aggregates `SETTINGS#model_check` / `current` (lambda/shared/model_check.py,
 * its key's one home lambda/shared/model_pick.py `CHECK_KEY`). Every model call reads it, so a stray write could refuse
 * every job's and run's model call or move calls to pricier models; the settings API and its assist twin (one role,
 * `SettingsLambdaRole`) are its one writer.
 *
 * Only a write that REACHES the partition is answered with a Deny: an Allow with no `dynamodb:LeadingKeys` condition
 * (a table-wide write), or one whose LeadingKeys patterns match the partition. A write held by LeadingKeys to other
 * partitions cannot reach it, and adding a statement there would only grow policies near their size check
 * (api-stack-mcp.test.ts). Applied by applyAppAspects (lib/utils/app-aspects.ts) right after the audit-row guard,
 * on the same holders (audit-row-guard.ts `holderOf`), before the exact-grants rewrite.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type { IConstruct } from 'constructs';
import { z } from 'zod';
import { DocumentSchema, holderOf, WRITE_ACTIONS } from './audit-row-guard';

/** The model check's partition (lambda/shared/model_pick.py `CHECK_KEY`). */
export const MODEL_CHECK_PARTITION = 'SETTINGS#model_check';
/** The construct-path suffix of its one writer's role (the settings API and its assist twin share it). */
export const MODEL_CHECK_WRITER = '/SettingsLambdaRole';
/** The Sid of the Deny this module adds. */
export const ONE_WRITER_ROW_DENY_SID = 'DenyOneWriterRowWrites';

/** A row's partition, in a table, and the construct-path suffixes of the holders allowed to write it. */
export interface OneWriterRow {
  readonly table: dynamodb.ITable;
  readonly partitionKey: string;
  readonly writerPathSuffixes: readonly string[];
}

/** Every one-writer row of the app's tables (only those the scope has). */
export function oneWriterRowsFor(tables: { readonly aggregatesTable?: dynamodb.ITable }): OneWriterRow[] {
  const { aggregatesTable } = tables;
  return aggregatesTable === undefined ? []
    : [{ table: aggregatesTable, partitionKey: MODEL_CHECK_PARTITION, writerPathSuffixes: [MODEL_CHECK_WRITER] }];
}

const DENIED_ACTIONS = ['dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem'];
/** The operators a grant holds LeadingKeys with (lib/utils/table-write-grants.ts and the hand-written statements). */
const KEY_OPERATORS = ['ForAllValues:StringLike', 'ForAllValues:StringEquals', 'StringLike', 'StringEquals'];

const StatementSchema = z.looseObject({
  Effect: z.string().optional(),
  Action: z.union([z.string(), z.array(z.string())]).optional(),
  Resource: z.union([z.string(), z.array(z.unknown())]).optional(),
  Condition: z.record(z.string(), z.unknown()).optional(),
});
const KeysSchema = z.looseObject({ 'dynamodb:LeadingKeys': z.union([z.string(), z.array(z.string())]) });

/** IAM's StringLike on one key: `*` any run, `?` one character. */
function iamLike(pattern: string, key: string): boolean {
  const source = pattern.replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\?/g, '.');
  return new RegExp(`^${source}$`).test(key);
}

/** The LeadingKeys patterns a statement's condition holds its keys to, or undefined when it holds none. */
function leadingKeys(condition: Record<string, unknown> | undefined): string[] | undefined {
  for (const operator of KEY_OPERATORS) {
    const keys = KeysSchema.safeParse(condition?.[operator]);
    if (keys.success) return [keys.data['dynamodb:LeadingKeys']].flat();
  }
  return undefined;
}

/** Whether one statement allows a write on `tableArn` that can reach `partitionKey`. */
function reaches(raw: unknown, tableArn: string, partitionKey: string): boolean {
  const statement = StatementSchema.parse(raw);
  const actions = [statement.Action ?? []].flat();
  if ((statement.Effect ?? 'Allow') !== 'Allow' || !actions.some((action) => WRITE_ACTIONS.has(action))) return false;
  if (![statement.Resource ?? []].flat().includes(tableArn)) return false;
  const keys = leadingKeys(statement.Condition);
  return keys === undefined || keys.some((pattern) => iamLike(pattern, partitionKey));
}

/** Add the Denies to every role and customer-managed policy under `scope` (see the module comment). */
export function applyOneWriterRowGuard(scope: IConstruct, rows: readonly OneWriterRow[]): void {
  if (rows.length === 0) return;
  for (const construct of scope.node.findAll()) {
    const holder = holderOf(construct);
    if (holder === undefined) continue;
    const statements = DocumentSchema.parse(holder.document.toJSON())?.Statement ?? [];
    const denied = rows.filter((row) => !row.writerPathSuffixes.some((suffix) => holder.path.endsWith(suffix))
      && statements.some((raw) => reaches(raw, row.table.tableArn, row.partitionKey)));
    if (denied.length === 0) continue;
    // One statement per holder: the tables and partitions together (each partition name is its table's own).
    holder.add(new iam.PolicyStatement({
      sid: ONE_WRITER_ROW_DENY_SID,
      effect: iam.Effect.DENY,
      actions: DENIED_ACTIONS,
      resources: [...new Set(denied.map((row) => row.table.tableArn))],
      conditions: {
        'ForAnyValue:StringEquals': { 'dynamodb:LeadingKeys': [...new Set(denied.map((row) => row.partitionKey))] },
      },
    }));
  }
}
