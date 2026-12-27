/**
 * The deploy-time seeds that write one row of one table on their stack's creation (source-policy-default-seed.ts,
 * retention-defaults-seed.ts, plans-backfill-seed.ts, review-index-seed.ts): the two reads that tell the stack's
 * creation from an update, DescribeStacks on its own stack (`AWS::StackId`), to see `CREATE_IN_PROGRESS`, and
 * DescribeTable on the table whose age tells a born deployment (the one it writes, or `dataTable`), to see that table
 * is no older than the stack; and the seed itself (`createCreationSeed`), its properties the table's name and this
 * release, its one write a PutItem in its own partition. A backfill's mark (`createBornMarkSeed`) is one such seed,
 * every one of them run by the one handler lambda/custom_resources/born_mark.py.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as lambda from 'aws-cdk-lib/aws-lambda';

import { appVersion } from '../utils/connector-version';
import { grantKeyScopedWrites } from '../utils/table-write-grants';
import { createInlineSeed } from './core-auth';

/** The one handler of every backfill mark's seed (`createBornMarkSeed`). */
export const BORN_MARK_SOURCE_FILE = 'born_mark.py';

/** Grant `seed` DescribeStacks on its own stack and DescribeTable on `table`, nothing more. */
function grantCreationReads(seed: lambda.IFunction, table: dynamodb.ITable): void {
  seed.addToRolePolicy(new iam.PolicyStatement({
    actions: ['cloudformation:DescribeStacks'],
    resources: [cdk.Aws.STACK_ID],
  }));
  seed.addToRolePolicy(new iam.PolicyStatement({
    actions: ['dynamodb:DescribeTable'],
    resources: [table.tableArn],
  }));
}

/** What one creation seed names: its handler's file and names, its resource type and the partition it writes. */
export interface CreationSeed {
  readonly baseName: string;
  readonly sourceFile: string;
  readonly description: string;
  readonly resourceType: string;
  /** The partition of its one conditional PutItem (`dynamodb:LeadingKeys`; IAM cannot pin the sort key). */
  readonly putPartition: string;
  /** Any read of its own, granted between the creation reads and the PutItem. */
  readonly grant?: (seed: lambda.Function) => void;
  /** The table whose age tells a born deployment, when it is not the one written (property `DataTableName`). */
  readonly dataTable?: dynamodb.ITable;
  /** Its own properties, beside `TableName`, `Release` and `DataTableName`. */
  readonly properties?: Readonly<Record<string, string | readonly string[]>>;
}

/**
 * The seed `id` of `table` (createInlineSeed): its properties the table's name and this release (and the data table's
 * name, and `seed.properties`), its grants exactly the creation reads, `seed.grant`'s own, then the PutItem in
 * `seed.putPartition` with the table key's write actions and Decrypt (KEY_ACTIONS_FOR_WRITE_ONLY_GRANT: a write-only
 * role needs Decrypt for its first write).
 */
export function createCreationSeed(
  stack: cdk.Stack, table: dynamodb.ITable, uniqueName: (baseName: string) => string, id: string, seed: CreationSeed,
): cdk.CustomResource {
  return createInlineSeed({ stack, uniqueName }, id, {
    baseName: seed.baseName,
    sourceFile: seed.sourceFile,
    description: seed.description,
    resourceType: seed.resourceType,
    properties: {
      TableName: table.tableName, Release: appVersion(),
      ...(seed.dataTable === undefined ? {} : { DataTableName: seed.dataTable.tableName }),
      ...seed.properties,
    },
    grant: (handler) => {
      grantCreationReads(handler, seed.dataTable ?? table);
      seed.grant?.(handler);
      grantKeyScopedWrites(table, handler, ['PutItem'], [seed.putPartition]);
    },
  });
}

/** A backfill mark's seed: its names, the mark's key and the flags it sets true, and the table holding the rows. */
export interface BornMarkSeed {
  readonly baseName: string;
  readonly description: string;
  readonly resourceType: string;
  /** The mark's partition (its PutItem's `dynamodb:LeadingKeys`) and sort key. */
  readonly markPartition: string;
  readonly markSort: string;
  /** Attributes the mark sets true (the review-date index's `all_scopes`). */
  readonly flags?: readonly string[];
  /** The table holding the rows the backfill keys, when it is not the mark's (its age tells a born deployment). */
  readonly dataTable?: dynamodb.ITable;
}

/**
 * The seed `id` putting a backfill's mark in `table` on a born deployment's creation (born_mark.py; never on an
 * update, never over a mark there), so a deployment that stores no row from before the release runs no backfill.
 */
export function createBornMarkSeed(
  stack: cdk.Stack, table: dynamodb.ITable, uniqueName: (baseName: string) => string, id: string, seed: BornMarkSeed,
): cdk.CustomResource {
  return createCreationSeed(stack, table, uniqueName, id, {
    baseName: seed.baseName,
    sourceFile: BORN_MARK_SOURCE_FILE,
    description: seed.description,
    resourceType: seed.resourceType,
    putPartition: seed.markPartition,
    dataTable: seed.dataTable,
    properties: {
      MarkPk: seed.markPartition, MarkSk: seed.markSort,
      ...(seed.flags === undefined ? {} : { Flags: seed.flags }),
    },
  });
}
