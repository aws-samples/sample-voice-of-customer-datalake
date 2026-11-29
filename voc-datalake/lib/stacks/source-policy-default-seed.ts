/**
 * The seed of a new deployment's default PII policy (7.122.00; lambda/custom_resources/source_policy_default.py).
 *
 * New deployments redact personal data by default; existing ones keep their stored policy (absent: the legacy
 * `allow`) until an admin saves another. What tells a new deployment from an existing one is this stack's own status:
 * on the resource's Create, the handler reads its stack (`cloudformation:DescribeStacks` on `AWS::StackId`) and
 * voc-aggregates (`dynamodb:DescribeTable`), and only while the stack is `CREATE_IN_PROGRESS` does it put the
 * deployment's source profiles row (`SETTINGS#sources` / `config`) with `default_pii: redact`, `updated_by:
 * deployment`, this release and `default_pii_set` naming the deployment, never over a row already there. An upgrade
 * adds the resource too, but its stack is `UPDATE_IN_PROGRESS`: nothing is written. The stack's status does the work;
 * a table older than the stack is also left alone, a second guard no supported deploy reaches (a failed first create
 * deletes its table; a create over a retained table of the same name fails). Update and Delete do nothing (a
 * deleted stack keeps its data and its setting); a failed read fails the deploy (a new deployment that is not private
 * by default is worse than a failed first deploy).
 *
 * It lives in VocCoreStack, the stack that creates voc-aggregates, because a stack's status speaks for the tables it
 * holds: VocApiStack can be deleted and redeployed alone over a live table. Its role: those two reads, PutItem in
 * voc-aggregates' `SETTINGS#sources` partition only (`dynamodb:LeadingKeys`; IAM cannot pin the sort key: the call
 * names `config`), and the table key's Decrypt with its write actions (every write-only grant's,
 * table-write-grants.ts). It writes no audit row (the row's `default_pii_set` says where the default came from, and
 * every save that keeps the default carries it; the audit trail starts at an admin's first change), so the audit-row
 * guard gives its role the non-writer's Deny on voc-aggregates (applyAppAspects, as for every role that writes the table).
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

import { appVersion } from '../utils/connector-version';
import { grantKeyScopedWrites } from '../utils/table-write-grants';
import { createInlineSeed } from './core-auth';

/** Its own custom-resource type. */
export const SOURCE_POLICY_DEFAULT_SEED_TYPE = 'Custom::SourcePolicyDefaultSeed';
/** The row's partition (lambda/shared/source_profiles.py `SOURCES_SETTINGS_KEY`). */
export const SOURCE_POLICY_DEFAULT_PARTITION = 'SETTINGS#sources';

/** The seed (the header): its handler, exactly its grants, its provider and the resource. */
export function seedSourcePolicyDefault(
  stack: cdk.Stack, aggregatesTable: dynamodb.ITable, uniqueName: (baseName: string) => string,
): cdk.CustomResource {
  return createInlineSeed({ stack, uniqueName }, 'SourcePolicyDefaultSeed', {
    baseName: 'voc-source-policy-seed',
    sourceFile: 'source_policy_default.py',
    description: "Writes a new deployment's default PII policy (redact); an existing deployment keeps its own",
    resourceType: SOURCE_POLICY_DEFAULT_SEED_TYPE,
    properties: { TableName: aggregatesTable.tableName, Release: appVersion() },
    grant: (seed) => {
      seed.addToRolePolicy(new iam.PolicyStatement({
        actions: ['cloudformation:DescribeStacks'],
        resources: [cdk.Aws.STACK_ID],
      }));
      seed.addToRolePolicy(new iam.PolicyStatement({
        actions: ['dynamodb:DescribeTable'],
        resources: [aggregatesTable.tableArn],
      }));
      // The PutItem, and the table key's write actions with its Decrypt (KEY_ACTIONS_FOR_WRITE_ONLY_GRANT: a
      // write-only role needs Decrypt for its first write).
      grantKeyScopedWrites(aggregatesTable, seed, ['PutItem'], [SOURCE_POLICY_DEFAULT_PARTITION]);
    },
  });
}
