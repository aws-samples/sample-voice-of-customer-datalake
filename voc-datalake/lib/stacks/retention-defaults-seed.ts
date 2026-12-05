/**
 * The platform's retention defaults of a deployment born on workspaces (3h-S12a; lambda/custom_resources/
 * retention_defaults_born.py; docs/multi-workspace.md, "The retention windows' platform home").
 *
 * A born deployment starts with the platform row present and empty: written, never inferred from an absent row (absent
 * keeps meaning "the windows have not moved yet", and every reader keeps refusing it). VocCoreStack builds it only when
 * its `workspacesNative` prop is true (the projects' switch as bin/ decides it), so the default synth, and every
 * deployed template without the switch, does not move. On the resource's Create, only with `PROJECTS_RESOLVE` on and
 * while VocCoreStack is `CREATE_IN_PROGRESS` on a voc-aggregates no older than it, the handler reads the deployment's
 * source profiles (`SETTINGS#sources`) and, when none holds a window, puts `PLATFORM#retention` / `config` with no
 * window and `state: stripped`, by one conditional put (`attribute_not_exists(pk)`), so it never replaces a row
 * already there. A profile holding a window: nothing is written, the ids are logged, and the operator moves them with
 * scripts/retention/move_windows.py. An existing deployment that turns the switch on gets the resource on an update
 * (`UPDATE_IN_PROGRESS`): nothing is written either. A table older than the stack is left alone too: a create that
 * adopts a retained voc-aggregates (`cdk deploy --import-existing-resources`) runs `CREATE_IN_PROGRESS` over it. Update
 * and Delete do nothing; a failed read fails the deploy.
 *
 * Deploy-time, in VocCoreStack, not on the first workspace's create: every stack that ingests or runs voc-retention
 * depends on VocCoreStack, so the row is there before the first ingestion, the first retention run and the first
 * workspace alike (a born deployment can ingest and run its retention schedule before any workspace exists), and a
 * stack's status speaks for the table it holds (source-policy-default-seed.ts). Its role: DescribeStacks on its own
 * stack, DescribeTable on voc-aggregates, GetItem in `SETTINGS#sources` only, PutItem in `PLATFORM#retention` only
 * (`dynamodb:LeadingKeys`; IAM cannot pin the sort key), and the table key's write actions with Decrypt. It writes no
 * audit row (the row's `born`, `born_release` and `written_by: deployment` say where it came from; the windows route
 * records each later save's caller), so the audit-row guard gives it the non-writer's Deny, on `AUDIT#` partitions
 * only.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

import { appVersion } from '../utils/connector-version';
import { grantKeyScopedWrites } from '../utils/table-write-grants';
import { createInlineSeed } from './core-auth';

/** Its own custom-resource type. */
const RETENTION_DEFAULTS_SEED_TYPE = 'Custom::RetentionDefaultsBorn';
/** The row's partition (lambda/shared/retention_defaults.py `RETENTION_DEFAULTS_KEY`). */
const RETENTION_DEFAULTS_PARTITION = 'PLATFORM#retention';
/** The deployment's source profiles' partition (lambda/shared/source_profiles.py `SOURCES_SETTINGS_KEY`). */
const SOURCE_PROFILES_PARTITION = 'SETTINGS#sources';

/** The seed (the header): its handler, exactly its grants, its provider and the resource. */
export function seedRetentionDefaults(
  stack: cdk.Stack, aggregatesTable: dynamodb.ITable, uniqueName: (baseName: string) => string,
): cdk.CustomResource {
  return createInlineSeed({ stack, uniqueName }, 'RetentionDefaultsSeed', {
    baseName: 'voc-retention-defaults-seed',
    sourceFile: 'retention_defaults_born.py',
    description: "Writes a born deployment's empty platform retention defaults; an existing deployment moves its own",
    // jscpd:ignore-start — restates source_policy_default's shape on purpose: an inline seed stands alone (7.310.00)
    resourceType: RETENTION_DEFAULTS_SEED_TYPE,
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
    // jscpd:ignore-end
      // The profiles' one row, read to refuse a deployment whose profiles still hold a window.
      seed.addToRolePolicy(new iam.PolicyStatement({
        actions: ['dynamodb:GetItem'],
        resources: [aggregatesTable.tableArn],
        conditions: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [SOURCE_PROFILES_PARTITION] } },
      }));
      // The conditional PutItem, and the table key's write actions with its Decrypt (KEY_ACTIONS_FOR_WRITE_ONLY_GRANT).
      grantKeyScopedWrites(aggregatesTable, seed, ['PutItem'], [RETENTION_DEFAULTS_PARTITION]);
    },
  });
}
