/**
 * The plugin config history guard (lib/utils/history-row-guard.ts, 8.00.00, G136) on the whole app: every role and
 * customer-managed policy that writes voc-aggregates is denied the writes of a workspace's
 * `WS#{ws}#PLUGIN_CONFIG#HISTORY` rows that are not its own; the integrations and scrapers APIs may only put one, the
 * workspace's hard delete may only remove them; and one stack's applyHistoryRowGuard, case by case.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { IamPolicySchema, type IamStatement } from '../test-support/iam-statements';
import { cleanupAssemblyDirs, HARD_DELETE_BUILD, synthApp } from '../test-support/synth-app';
import { guardDeniesIn } from './audit-row-guard';
import { byCodeUnit } from './compare';
import {
  HISTORY_DENY_SID, HISTORY_PARTITION_PATTERN, HISTORY_POLICY_ID_PREFIX, applyHistoryRowGuard,
} from './history-row-guard';

const WRITES = /^dynamodb:(PutItem|UpdateItem|DeleteItem|BatchWriteItem|\*)$/;
const ALL_WRITES = ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem'];
const CONDITION = { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [HISTORY_PARTITION_PATTERN] } };
/** The history rows' writers, as the app names their roles, and the policy each attaches. */
const WRITERS: Record<string, string> = {
  'VocApiStack/IntegrationsLambdaRole': 'PutOnly',
  'VocApiStack/ScrapersLambdaRole': 'PutOnly',
  'VocProcessingStack/WorkspaceDeleteWorkerDeleteRole': 'DeleteOnly',
};
/** What each policy denies on the history rows. */
const DENIED: Record<string, string[]> = {
  NoWrites: ALL_WRITES,
  PutOnly: ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:UpdateItem'],
  DeleteOnly: ['dynamodb:PutItem', 'dynamodb:UpdateItem'],
};

/** IAM's StringLike on one key: `*` any run, `?` one character. */
const iamLike = (pattern: string, key: string): boolean => new RegExp(`^${pattern
  .replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\?/g, '.')}$`).test(key);

describe('the history partition pattern', () => {
  it('matches any one workspace\'s history partition and nothing beside it', () => {
    // lambda/shared/ws_repo.py plugin_config_history_pk(WorkspaceScope(ws)).
    expect(iamLike(HISTORY_PARTITION_PATTERN, 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PLUGIN_CONFIG#HISTORY')).toBe(true);
    for (const other of ['WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PLUGIN_CONFIG', 'WS#ws_short#PLUGIN_CONFIG#HISTORY',
      'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SOURCE#x#PLUGIN_CONFIG#HISTORY', 'PLUGIN_CONFIG#HISTORY']) {
      expect(iamLike(HISTORY_PARTITION_PATTERN, other), other).toBe(false);
    }
  });
});

const synthed = synthApp(ENGINEERING_OFF, undefined, HARD_DELETE_BUILD);
afterAll(cleanupAssemblyDirs);

const TemplateSchema = z.object({
  Resources: z.record(z.string(), z.object({ Type: z.string(), Properties: z.unknown().optional() }).loose()),
  Outputs: z.record(z.string(), z.unknown()).optional(),
});
const RoleSchema = z.object({ Properties: z.object({ ManagedPolicyArns: z.array(z.unknown()).optional() }) });
const OutputSchema = z.object({ Value: z.object({ Ref: z.string() }), Export: z.object({ Name: z.string() }) });
const ImportSchema = z.object({ 'Fn::ImportValue': z.string() });
const RefSchema = z.object({ Ref: z.string() });

const templates = new Map(synthed.stackNames.map((stack) => [stack, TemplateSchema.parse(synthed.template(stack))]));
const withoutHash = (id: string): string => id.replace(/(?:DefaultPolicy|OverflowPolicy\d+)?[0-9A-F]{8}$/, '');
/** Every export of the app → `<Stack>/<logical id>` of what it exports. */
const exported = new Map([...templates].flatMap(([stack, template]) => Object.values(template.Outputs ?? {})
  .flatMap((output) => {
    const parsed = OutputSchema.safeParse(output);
    return parsed.success ? [[parsed.data.Export.Name, `${stack}/${parsed.data.Value.Ref}`] as const] : [];
  })));

interface Holder { readonly key: string; readonly kind: 'role' | 'policy'; readonly statements: IamStatement[] }

/** Every role (its default and overflow policies) and customer-managed policy of the app, with its statements. */
function holders(): Holder[] {
  const byKey = new Map<string, Holder>();
  for (const [stack, template] of templates) {
    for (const [id, resource] of Object.entries(template.Resources)) {
      const policy = IamPolicySchema.safeParse(resource);
      if (!policy.success || !['AWS::IAM::Policy', 'AWS::IAM::ManagedPolicy'].includes(resource.Type)) continue;
      // A role's default policy and the overflow policies CDK splits off it (managed policies) are the role's.
      const kind = /(?:DefaultPolicy|OverflowPolicy\d+)[0-9A-F]{8}$/.test(id) ? 'role' : 'policy';
      const key = `${stack}/${withoutHash(id)}`;
      const statements = [...(byKey.get(key)?.statements ?? []), ...policy.data.Properties.PolicyDocument.Statement];
      byKey.set(key, { key, kind, statements });
    }
  }
  return [...byKey.values()];
}

const onAggregates = (statement: IamStatement): boolean => /AggregatesTable[0-9A-F]{8}/.test(JSON.stringify(statement.Resource));
const writesAggregates = (holder: Holder): boolean => holder.statements.some((s) => (s.Effect ?? 'Allow') === 'Allow'
  && [s.Action].flat().some((action) => WRITES.test(action)) && onAggregates(s));

/** The history policies (`NoWrites`, `PutOnly`, `DeleteOnly`) the role `key` attaches, by its `ManagedPolicyArns`. */
function attachedHistoryPolicies(key: string): string[] {
  const [stack, roleId] = key.split('/');
  const template = templates.get(stack ?? '');
  const [, role] = Object.entries(template?.Resources ?? {})
    .find(([id, resource]) => resource.Type === 'AWS::IAM::Role' && withoutHash(id) === roleId) ?? [];
  const arns = RoleSchema.safeParse(role).data?.Properties.ManagedPolicyArns ?? [];
  return arns.flatMap((arn) => {
    const imported = ImportSchema.safeParse(arn);
    const local = RefSchema.safeParse(arn);
    const localTarget = local.success ? `${stack}/${local.data.Ref}` : undefined;
    const target = imported.success ? exported.get(imported.data['Fn::ImportValue']) : localTarget;
    const policyId = target?.split('/')[1] ?? '';
    return policyId.startsWith(HISTORY_POLICY_ID_PREFIX) ? [withoutHash(policyId).slice(HISTORY_POLICY_ID_PREFIX.length)] : [];
  });
}

const historyDenies = (statements: IamStatement[]): IamStatement[] => statements.filter((s) => s.Sid === HISTORY_DENY_SID);
const all = holders();
const writers = all.filter((holder) => writesAggregates(holder) && !holder.key.includes(`/${HISTORY_POLICY_ID_PREFIX}`));
const roleWriters = writers.filter((holder) => holder.kind === 'role');
/** A role's own Denies policy (`<role>DeniesPolicy`, lib/utils/audit-row-guard.ts `guardDeniesIn`), when it has one. */
const ownDenies = (key: string): Holder | undefined => all.find((holder) => holder.key === `${key}DeniesPolicy`);

describe('plugin config history rows across every stack', () => {
  it('finds the app\'s voc-aggregates writers, the three history writers among them', () => {
    expect(writers.length).toBeGreaterThan(20);
    expect(Object.keys(WRITERS).filter((key) => !writers.some((holder) => holder.key === key))).toStrictEqual([]);
  });

  const madePolicies = () => all.filter((holder) => holder.key.includes(`/${HISTORY_POLICY_ID_PREFIX}`));

  it('makes the three history policies once, in VocCoreStack', () => {
    expect(madePolicies().map((holder) => holder.key).sort(byCodeUnit)).toStrictEqual(['DeleteOnly', 'NoWrites', 'PutOnly']
      .map((variant) => `VocCoreStack/${HISTORY_POLICY_ID_PREFIX}${variant}`));
  });

  it.each(['DeleteOnly', 'NoWrites', 'PutOnly'])('makes %s one statement, a Deny of its actions', (variant) => {
    const policy = madePolicies().find((holder) => holder.key === `VocCoreStack/${HISTORY_POLICY_ID_PREFIX}${variant}`);
    expect(policy?.statements).toHaveLength(1);
    const deny = policy?.statements[0];
    expect(deny?.Effect).toBe('Deny');
    expect([deny?.Action ?? []].flat().sort(byCodeUnit)).toStrictEqual(DENIED[variant]);
  });

  it.each(['DeleteOnly', 'NoWrites', 'PutOnly'])('holds %s\'s Deny to the history partition on voc-aggregates', (variant) => {
    const policy = madePolicies().find((holder) => holder.key === `VocCoreStack/${HISTORY_POLICY_ID_PREFIX}${variant}`);
    const deny = policy?.statements[0];
    expect(deny?.Condition).toStrictEqual(CONDITION);
    expect(onAggregates(deny ?? { Action: [] })).toBe(true);
  });

  it.each(roleWriters.filter((holder) => ownDenies(holder.key) === undefined).map((holder) => [holder.key]))(
    '%s attaches exactly its history policy, and carries no copy of it inline', (key) => {
      expect(attachedHistoryPolicies(key)).toStrictEqual([WRITERS[key] ?? 'NoWrites']);
      expect(historyDenies(writers.find((holder) => holder.key === key)?.statements ?? [])).toStrictEqual([]);
    });

  it('finds the retention worker\'s role among the roles with a Denies policy of their own', () => {
    expect(roleWriters.filter((holder) => ownDenies(holder.key) !== undefined).map((holder) => holder.key))
      .toStrictEqual(['VocProcessingStack/RetentionWorkerRetentionRole']);
  });

  const ownDeniesHolders = roleWriters.filter((holder) => ownDenies(holder.key) !== undefined).map((holder) => [holder.key]);
  it.each(ownDeniesHolders)(
    '%s (its guards\' Denies in a policy of its own) attaches no history policy and carries no history Deny elsewhere',
    (key) => {
      expect(attachedHistoryPolicies(key)).toStrictEqual([]);
      expect(historyDenies(writers.find((holder) => holder.key === key)?.statements ?? [])).toStrictEqual([]);
    });

  it.each(ownDeniesHolders)(
    '%s (its guards\' Denies in a policy of its own) carries its one history Deny there',
    (key) => {
      const [deny, ...more] = historyDenies(ownDenies(key)?.statements ?? []);
      expect(more).toStrictEqual([]);
      expect([deny?.Action ?? []].flat().sort(byCodeUnit)).toStrictEqual(DENIED[WRITERS[key] ?? 'NoWrites']);
      expect(deny?.Condition).toStrictEqual(CONDITION);
    });

  it.each(writers.filter((holder) => holder.kind === 'policy').map((holder) => [holder.key]))(
    '%s (a customer-managed policy writing voc-aggregates) carries the no-writes Deny in itself', (key) => {
      const [deny, ...more] = historyDenies(writers.find((holder) => holder.key === key)?.statements ?? []);
      expect(more).toStrictEqual([]);
      expect([deny?.Action ?? []].flat().sort(byCodeUnit)).toStrictEqual(ALL_WRITES);
      expect(deny?.Condition).toStrictEqual(CONDITION);
    });

  it('attaches no history policy to a role that does not write voc-aggregates', () => {
    const readers = all.filter((holder) => holder.kind === 'role' && !writesAggregates(holder));
    expect(readers.length).toBeGreaterThan(0);
    expect(readers.filter((holder) => attachedHistoryPolicies(holder.key).length > 0).map((holder) => holder.key))
      .toStrictEqual([]);
  });
});

describe('applyHistoryRowGuard (one app)', () => {
  function build(): { app: cdk.App; core: cdk.Stack; stack: cdk.Stack; table: dynamodb.Table } {
    const app = new cdk.App();
    const core = new cdk.Stack(app, 'Core');
    const table = new dynamodb.Table(core, 'Aggregates', { partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING } });
    return { app, core, stack: new cdk.Stack(app, 'Api'), table };
  }
  const putter = (scope: cdk.Stack, id: string, table: dynamodb.ITable): iam.Role => {
    const role = new iam.Role(scope, id, { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
    table.grant(role, 'dynamodb:PutItem');
    return role;
  };
  const managedPolicies = (template: Template) => Object.keys(template.findResources('AWS::IAM::ManagedPolicy'))
    .map((id) => id.replace(/[0-9A-F]{8}$/, '')).sort(byCodeUnit);

  it('a writer attaches the no-writes policy, made in the table\'s stack; a named writer its own variant', () => {
    const { app, core, stack, table } = build();
    putter(stack, 'SomeRole', table);
    putter(stack, 'IntegrationsLambdaRole', table);
    applyHistoryRowGuard(app, table);
    expect(managedPolicies(Template.fromStack(core)))
      .toStrictEqual([`${HISTORY_POLICY_ID_PREFIX}NoWrites`, `${HISTORY_POLICY_ID_PREFIX}PutOnly`]);
    expect(managedPolicies(Template.fromStack(stack))).toStrictEqual([]);
    const roles = Template.fromStack(stack).findResources('AWS::IAM::Role');
    for (const [id, variant] of [['SomeRole', 'NoWrites'], ['IntegrationsLambdaRole', 'PutOnly']] as const) {
      const [, role] = Object.entries(roles).find(([logicalId]) => logicalId.startsWith(id)) ?? [];
      expect(JSON.stringify(RoleSchema.parse(role).Properties.ManagedPolicyArns)).toContain(`${HISTORY_POLICY_ID_PREFIX}${variant}`);
    }
  });

  it('a reader gets nothing, and no policy is made when nothing writes the table', () => {
    const { app, core, stack, table } = build();
    const reader = new iam.Role(stack, 'Reader', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
    table.grantReadData(reader);
    applyHistoryRowGuard(app, table);
    expect(managedPolicies(Template.fromStack(core))).toStrictEqual([]);
    expect(RoleSchema.parse(Object.values(Template.fromStack(stack).findResources('AWS::IAM::Role'))[0])
      .Properties.ManagedPolicyArns).toBeUndefined();
  });

  it('a customer-managed policy that writes the table carries the Deny in itself', () => {
    const { app, stack, table } = build();
    new iam.ManagedPolicy(stack, 'Writes', { statements: [new iam.PolicyStatement({
      actions: ['dynamodb:UpdateItem'], resources: [table.tableArn] })] });
    applyHistoryRowGuard(app, table);
    const policies = Template.fromStack(stack).findResources('AWS::IAM::ManagedPolicy');
    const [, written] = Object.entries(policies).find(([id]) => id.startsWith('Writes')) ?? [];
    const statements = IamPolicySchema.parse(written).Properties.PolicyDocument.Statement;
    expect(statements.filter((s) => s.Sid === HISTORY_DENY_SID).map((s) => [s.Action].flat().sort(byCodeUnit)))
      .toStrictEqual([ALL_WRITES]);
  });

  it('a role whose guards\' Denies have a policy of their own gets the Deny there, and no history policy', () => {
    const { app, core, stack, table } = build();
    const role = putter(stack, 'OwnDeniesRole', table);
    const denies = new iam.ManagedPolicy(role, 'DeniesPolicy', { roles: [role], statements: [new iam.PolicyStatement({
      effect: iam.Effect.DENY, actions: ['s3:DeleteObject'], resources: ['arn:aws:s3:::bucket/kept/*'] })] });
    guardDeniesIn(role, denies);
    applyHistoryRowGuard(app, table);
    expect(managedPolicies(Template.fromStack(core))).toStrictEqual([]);
    const [, roleResource] = Object.entries(Template.fromStack(stack).findResources('AWS::IAM::Role'))
      .find(([id]) => id.startsWith('OwnDeniesRole')) ?? [];
    expect(RoleSchema.parse(roleResource).Properties.ManagedPolicyArns).toBeUndefined();
    const [, written] = Object.entries(Template.fromStack(stack).findResources('AWS::IAM::ManagedPolicy'))
      .find(([id]) => id.startsWith('OwnDeniesRoleDeniesPolicy')) ?? [];
    const statements = IamPolicySchema.parse(written).Properties.PolicyDocument.Statement;
    expect(statements.filter((s) => s.Sid === HISTORY_DENY_SID).map((s) => [s.Action].flat().sort(byCodeUnit)))
      .toStrictEqual([ALL_WRITES]);
  });

  it('does nothing without the table', () => {
    const { app, stack, table } = build();
    putter(stack, 'SomeRole', table);
    applyHistoryRowGuard(app, undefined);
    expect(JSON.stringify(Template.fromStack(stack).toJSON())).not.toContain(HISTORY_POLICY_ID_PREFIX);
  });
});
