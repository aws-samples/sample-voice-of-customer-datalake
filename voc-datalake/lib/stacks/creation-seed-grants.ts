/**
 * The deploy-time seeds that write one row of one table on their stack's creation (source-policy-default-seed.ts,
 * retention-defaults-seed.ts, plans-backfill-seed.ts): the two reads that tell the stack's creation from an update,
 * DescribeStacks on its own stack (`AWS::StackId`), to see `CREATE_IN_PROGRESS`, and DescribeTable on the one table it
 * writes, to see that table is no older than the stack; and the seed itself (`createCreationSeed`), its properties the
 * table's name and this release, its one write a PutItem in its own partition.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as lambda from 'aws-cdk-lib/aws-lambda';

import { appVersion } from '../utils/connector-version';
import { grantKeyScopedWrites } from '../utils/table-write-grants';
import { createInlineSeed } from './core-auth';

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
}

/**
 * The seed `id` of `table` (createInlineSeed): its properties the table's name and this release, its grants exactly
 * the creation reads, `seed.grant`'s own, then the PutItem in `seed.putPartition` with the table key's write actions
 * and Decrypt (KEY_ACTIONS_FOR_WRITE_ONLY_GRANT: a write-only role needs Decrypt for its first write).
 */
export function createCreationSeed(
  stack: cdk.Stack, table: dynamodb.ITable, uniqueName: (baseName: string) => string, id: string, seed: CreationSeed,
): cdk.CustomResource {
  return createInlineSeed({ stack, uniqueName }, id, {
    baseName: seed.baseName,
    sourceFile: seed.sourceFile,
    description: seed.description,
    resourceType: seed.resourceType,
    properties: { TableName: table.tableName, Release: appVersion() },
    grant: (handler) => {
      grantCreationReads(handler, table);
      seed.grant?.(handler);
      grantKeyScopedWrites(table, handler, ['PutItem'], [seed.putPartition]);
    },
  });
}
