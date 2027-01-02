/**
 * Test support: IAM statements of a synthesized template, normalized for
 * least-privilege assertions (exact action SETS per resource).
 *
 * Template values arrive as `unknown`; they are parsed with Zod rather than
 * asserted, so a shape drift fails loudly instead of matching nothing.
 */
import { expect } from 'vitest';
import { Match, type Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';
import { AUDIT_DENY_CHANGE_SID, AUDIT_DENY_OTHER_PARTITION_SID, AUDIT_DENY_WRITE_SID } from '../utils/audit-row-guard';
import { byCodeUnit } from '../utils/compare';
import { HISTORY_DENY_SID } from '../utils/history-row-guard';
import { ONE_WRITER_ROW_DENY_SID } from '../utils/one-writer-rows';

/** The condition of the migration's freeze read (lib/utils/workspace-resolution-grants.ts
 *  `grantMigrationFreezeRead`): GetItem of `MIGRATION#freeze` held to `pk` and `sk`, a projection required; written
 *  out here rather than built from its constants, so a change to either side shows. */
export const MIGRATION_FREEZE_READ_CONDITION = {
  'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['MIGRATION#freeze'] },
  'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk'] },
  StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
  Null: { 'dynamodb:Attributes': 'false' },
} as const;

/** The condition of the cut-over's mark read (lib/utils/workspace-resolution-grants.ts
 *  `grantMigrationMarkRead`): GetItem of `MIGRATION#mark` held to `pk`, `sk` and `migrated_to`, a projection
 *  required; written out, as the freeze's is. */
export const MIGRATION_MARK_READ_CONDITION = {
  'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['MIGRATION#mark'] },
  'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'migrated_to'] },
  StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
  Null: { 'dynamodb:Attributes': 'false' },
} as const;

/** The condition of the `default` slug's guard read (lib/utils/workspace-resolution-grants.ts
 *  `grantDefaultGuardRead`, M3-2): GetItem of `SLUG#default` held to `pk`, `sk` and `workspace_id`, a projection
 *  required; written out, as the freeze's is. */
export const DEFAULT_GUARD_READ_CONDITION = {
  'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['SLUG#default'] },
  'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'workspace_id'] },
  StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
  Null: { 'dynamodb:Attributes': 'false' },
} as const;

/** The three reads a role that refuses writes under M3's freeze holds beside its own (M3-2: the freeze row, the
 *  cut-over's mark, the `default` slug's guard; lib/utils/workspace-resolution-grants.ts `grantFreezeRefusalReads`),
 *  in their order, as a pin's `{ actions, condition }` entries. */
export const FREEZE_REFUSAL_READS = [MIGRATION_FREEZE_READ_CONDITION, MIGRATION_MARK_READ_CONDITION,
  DEFAULT_GUARD_READ_CONDITION].map((condition) => ({ actions: ['dynamodb:GetItem'], condition }));

/** The statements of a role that read M3's freeze row, the cut-over's mark or the default slug's guard, as a pin's
 *  `{ actions, condition }` entries in their order (compare with `FREEZE_REFUSAL_READS`). */
export function freezeRefusalReadsOf(statements: readonly { Action: unknown; Condition?: unknown }[]): unknown[] {
  return statements
    .filter((statement) => /MIGRATION#freeze|MIGRATION#mark|SLUG#default/.test(JSON.stringify(statement.Condition ?? {})))
    .map((statement) => ({ actions: [statement.Action].flat(), condition: statement.Condition }));
}

/** The condition of a workspace status read (lib/utils/workspace-resolution-grants.ts `grantWorkspaceStatusRead`):
 *  GetItem of `WS#*` rows held to `pk`, `sk` and `status`, a projection required. */
export const WORKSPACE_STATUS_READ_CONDITION = {
  'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*'] },
  'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'status'] },
  StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
  Null: { 'dynamodb:Attributes': 'false' },
} as const;

/** The condition of a slug guard read (lib/utils/workspace-resolution-grants.ts `grantWorkspaceSlugGuardRead`):
 *  GetItem of `SLUG#*` rows held to their keys, `workspace_id` and `deleted_at`, a projection required (the board
 *  pool's PreSignUp trigger, 7.513.00, and the engagement Lambda's public board page, 7.514.00). */
export const SLUG_GUARD_READ_CONDITION = {
  'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['SLUG#*'] },
  'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'workspace_id', 'deleted_at'] },
  StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
  Null: { 'dynamodb:Attributes': 'false' },
} as const;

/** The condition of a person's way of working read (the engineering broker's `WaysOfWorking`, the start's
 *  `StartReadsTheWayOfWorking`): GetItem of the people's flag partitions held to a row's `mode` and its key, a
 *  projection required. */
export const WAY_OF_WORKING_READ_CONDITION = {
  'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['USERFLAGS#*'] },
  'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'mode'] },
  StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
  // the projection required (the PR #606 review): ForAllValues alone passes a whole-row GetItem vacuously
  Null: { 'dynamodb:Attributes': 'false' },
} as const;

/** The condition of the workspaces' listing read: a Query of the `WORKSPACES` partition alone. */
export const WORKSPACES_LISTING_CONDITION = { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['WORKSPACES'] } } as const;

/** The conditions of `statements`' Queries on voc-workspaces (a resource naming `Workspaces`). */
export function workspacesQueryConditions(
  statements: readonly { actions: readonly string[]; resource: string; condition: unknown }[]): unknown[] {
  return statements.filter((s) => s.actions.includes('dynamodb:Query') && s.resource.includes('Workspaces'))
    .map((s) => s.condition);
}

const AUDIT_ROW_GUARD_SIDS: ReadonlySet<string> = new Set([AUDIT_DENY_CHANGE_SID, AUDIT_DENY_WRITE_SID,
  AUDIT_DENY_OTHER_PARTITION_SID, HISTORY_DENY_SID, ONE_WRITER_ROW_DENY_SID]);

/**
 * Whether a statement is one of the audit-row Denies (lib/utils/audit-row-guard.ts) that applyAppAspects adds to
 * every role writing a table that holds `AUDIT#*` rows, or (8.00.00) the plugin config history Deny
 * (lib/utils/history-row-guard.ts) every voc-aggregates writer carries or attaches, or (8.00.00) the one-writer rows'
 * Deny it adds beside them (lib/utils/one-writer-rows.ts). The statement readers here and in api-stack-template.ts
 * drop them: a per-role least-privilege case pins what the ROLE is granted, and those Denies are the same on every
 * writer, pinned once over the whole app by audit-row-guard.test.ts, history-row-guard.test.ts and
 * one-writer-rows.test.ts. The IAM-size cases read the raw template, so they still count them.
 */
export function isAuditRowGuardStatement(statement: { readonly Sid?: string }): boolean {
  if (statement.Sid === undefined) return false;
  // A role limited to one audit partition in two tables numbers the second Deny (`…OwnPartition2`).
  return AUDIT_ROW_GUARD_SIDS.has(statement.Sid.replace(/(?<=OwnPartition)\d+$/, ''));
}

/** One raw IAM statement as synthesized (`Effect` defaults to Allow when absent). */
export const IamStatementSchema = z.object({
  Sid: z.string().optional(),
  Effect: z.string().optional(),
  Action: z.union([z.string(), z.array(z.string())]),
  // (absent on a Deny with NotResource, which RawIamStatementSchema keeps: the workspace delete's parameter Deny)
  Resource: z.unknown().optional(),
  Condition: z.unknown().optional(),
});

/** One raw statement with every field a policy evaluator must see (NotAction and NotResource kept, so an evaluator
 *  can refuse them; any other field passed through). */
export const RawIamStatementSchema = IamStatementSchema.partial({ Action: true, Resource: true }).extend({
  NotAction: z.unknown().optional(),
  NotResource: z.unknown().optional(),
}).loose();

/** A raw statement's action patterns, for a policy evaluator: one with NotAction or NotResource, which no evaluator
 *  here models, is refused (throws), never guessed. */
export function evaluatedActions(statement: z.infer<typeof RawIamStatementSchema>): string[] {
  if (statement.NotAction !== undefined || statement.NotResource !== undefined) {
    throw new Error(`the evaluation does not model NotAction or NotResource (${statement.Sid ?? 'a statement'})`);
  }
  return [statement.Action ?? []].flat();
}

/** A role's inline policies, each with its `document`, and its managed policy ARNs (read loosely). */
export function rolePoliciesSchema<Document extends z.ZodType>(document: Document) {
  return z.looseObject({
    Policies: z.array(z.looseObject({ PolicyDocument: document })).optional(),
    ManagedPolicyArns: z.array(z.unknown()).optional(),
  });
}

/** A synthesized template's resources, each still `unknown` (parse the ones a case reads). */
export const TemplateResourcesSchema = z.object({ Resources: z.record(z.string(), z.unknown()) });

export type IamStatement = z.infer<typeof IamStatementSchema>;

/** A policy resource's properties: its attached roles and its statements. */
const PolicyPropertiesSchema = z.object({
  Roles: z.array(z.unknown()).optional(),
  PolicyDocument: z.object({ Statement: z.array(IamStatementSchema) }),
});

/** An `AWS::IAM::Policy` or `AWS::IAM::ManagedPolicy` resource: its type, attached roles and statements. */
export const IamAnyPolicySchema = z.object({
  Type: z.enum(['AWS::IAM::Policy', 'AWS::IAM::ManagedPolicy']),
  Properties: PolicyPropertiesSchema,
});

/** An `AWS::IAM::Policy` resource: its attached roles and its statements. */
export const IamPolicySchema = z.object({ Properties: PolicyPropertiesSchema });

/**
 * Over a whole synthesized app (synth-app.ts synthApp): `<Stack>/<RoleId>` → the statements of its default policy, of
 * those CDK split off it (`<RoleId>OverflowPolicy<n>`), of the one its guards' Denies go to when it names one
 * (`<RoleId>DeniesPolicy`, lib/utils/audit-row-guard.ts `guardDeniesIn`), of a second inline policy of its own
 * (`<RoleId>ObjectWritesPolicy`, lib/stacks/retention-object-writes.ts) and (8.00.00) of every customer-managed policy
 * attached to that one role alone (`Roles: [{Ref}]`, one role: its Denies may live in the role's Denies policy,
 * lib/utils/role-denies.ts); `<Stack>/<PolicyId>` → any other customer-managed policy's (its logical id without the
 * hash).
 */
export function statementsByRole(synthed: { readonly stackNames: readonly string[];
  template(stackName: string): Record<string, unknown> }): Map<string, IamStatement[]> {
  const out = new Map<string, IamStatement[]>();
  for (const stack of synthed.stackNames) {
    for (const [id, resource] of Object.entries(TemplateResourcesSchema.parse(synthed.template(stack)).Resources)) {
      const policy = IamAnyPolicySchema.safeParse(resource);
      if (!policy.success) continue;
      const roles = (policy.data.Properties.Roles ?? []).flatMap((role) => RoleRefSchema.safeParse(role).data?.Ref ?? []);
      const ownRole = policy.data.Type === 'AWS::IAM::ManagedPolicy' && roles.length === 1 ? roles[0] : undefined;
      const holder = ownRole === undefined
        ? id.replace(/(?:DefaultPolicy|OverflowPolicy\d+|DeniesPolicy|ObjectWritesPolicy)?[0-9A-F]{8}$/, '')
        : ownRole.replace(/[0-9A-F]{8}$/, '');
      const role = `${stack}/${holder}`;
      out.set(role, [...(out.get(role) ?? []), ...policy.data.Properties.PolicyDocument.Statement]);
    }
  }
  return out;
}

const RoleRefSchema = z.object({ Ref: z.string() });

/** Every statement of `template`'s inline policies (`AWS::IAM::Policy`), the guards' Denies included. */
export function inlinePolicyStatements(template: Template): IamStatement[] {
  return Object.values(template.findResources('AWS::IAM::Policy'))
    .flatMap((policy) => IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement);
}

/** The policies, inline and managed (CDK moves a long inline one's overflow into those), attached to the role whose
 *  logical id matches `roleIdPattern`; each still to be parsed. */
export function policiesAttachedTo(template: Template, roleIdPattern: string): unknown[] {
  const attached = { Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp(roleIdPattern) }]) } };
  return [...Object.values(template.findResources('AWS::IAM::Policy', attached)),
    ...Object.values(template.findResources('AWS::IAM::ManagedPolicy', attached))];
}

/** Every statement of `template`'s policies of `type` whose logical id starts with `idPrefix` (a construct's: its
 *  role's inline policy, its managed ones). */
export function policyStatementsUnder(template: Template, type: 'AWS::IAM::Policy' | 'AWS::IAM::ManagedPolicy',
  idPrefix: string): IamStatement[] {
  return Object.entries(template.findResources(type)).filter(([id]) => id.startsWith(idPrefix))
    .flatMap(([, resource]) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement);
}

/** The key part of each of a bucket statement's resources, after the bucket's ARN (`/prefix/*`); a resource of
 *  another shape as its JSON. */
export function objectKeysOf(statement: IamStatement): string[] {
  return [statement.Resource].flat()
    .map((resource) => /"(\/[^"]*)"\]\]\}$/.exec(JSON.stringify(resource))?.[1] ?? JSON.stringify(resource));
}

/** A statement's actions as a list (`Action` may be a single string). */
export function statementActions(statement: IamStatement): string[] {
  return Array.isArray(statement.Action) ? statement.Action : [statement.Action];
}

/** Whether `policy` is attached to the role with logical id `roleLogicalId` (`Roles: [{Ref}]`). */
export function isAttachedToRole(policy: z.infer<typeof IamPolicySchema>['Properties'], roleLogicalId: string): boolean {
  return (policy.Roles ?? []).some((role) => RoleRefSchema.safeParse(role).data?.Ref === roleLogicalId);
}

export interface NormalizedStatement {
  effect: string;
  actions: string[];
  /** The statement's `Resource`, serialized — match on logical-id substrings. */
  resource: string;
}

function normalize(statement: IamStatement): NormalizedStatement {
  return {
    effect: statement.Effect ?? 'Allow',
    actions: statementActions(statement),
    resource: JSON.stringify(statement.Resource),
  };
}

/**
 * Every customer-managed policy (`AWS::IAM::ManagedPolicy`) of the template,
 * parsed. A role can carry a grant in one of these instead of its default
 * inline policy (the Projects role's Bedrock grant does, for the inline quota),
 * so a least-privilege reader that scans only `AWS::IAM::Policy` goes blind.
 */
export function managedPolicies(template: Template): z.infer<typeof IamPolicySchema>['Properties'][] {
  return Object.values(template.findResources('AWS::IAM::ManagedPolicy'))
    .map((resource) => IamPolicySchema.parse(resource).Properties);
}

/**
 * Every statement of the one `AWS::IAM::Policy` attached to the role with
 * logical id `roleLogicalId` (by `Roles: [{Ref}]`), or — when `byIdPrefix` is
 * set — of the one policy whose own logical id starts with it. Without
 * `byIdPrefix`, the statements of customer-managed policies attached to the
 * role are included too: they are the role's permissions just the same.
 * The audit-row Denies are left out ({@link isAuditRowGuardStatement}).
 */
export function roleStatements(
  template: Template,
  roleLogicalId: string,
  options: { byIdPrefix?: boolean } = {},
): NormalizedStatement[] {
  const policies = Object.entries(template.findResources('AWS::IAM::Policy'))
    .map(([id, resource]) => ({ id, policy: IamPolicySchema.parse(resource).Properties }))
    .filter(({ id, policy }) => (options.byIdPrefix
      ? id.startsWith(roleLogicalId)
      : isAttachedToRole(policy, roleLogicalId)));
  // A role's inline policies: its default one, and (8.00.00) any of its own named under it
  // (`<RoleId>ObjectWritesPolicy`, lib/stacks/retention-object-writes.ts); never one of another role's.
  expect(policies.length, `expected an IAM policy for ${roleLogicalId}`).toBeGreaterThanOrEqual(1);
  expect(policies.filter(({ id }) => !id.startsWith(roleLogicalId.replace(/[0-9A-F]{8}$/, ''))).map(({ id }) => id),
    `every inline policy of ${roleLogicalId} is named under it`).toStrictEqual([]);
  const managed = options.byIdPrefix
    ? []
    : managedPolicies(template).filter((policy) => isAttachedToRole(policy, roleLogicalId));
  return [...policies.map(({ policy }) => policy), ...managed].flatMap((policy) => policy.PolicyDocument.Statement
    .filter((statement) => !isAuditRowGuardStatement(statement)).map(normalize));
}

/** An Allow statement with its condition: its actions, its `Resource` serialized and its `Condition`. */
export interface ConditionedStatement {
  actions: string[];
  resource: string;
  condition: unknown;
}

/**
 * The Allow statements, with their conditions, of every `AWS::IAM::Policy` attached to the role with logical id
 * `roleLogicalId` (the audit-row guard's Denies left out with every other Deny).
 */
export function allowedWithConditions(template: Template, roleLogicalId: string): ConditionedStatement[] {
  return Object.values(template.findResources('AWS::IAM::Policy'))
    .map((resource) => IamPolicySchema.parse(resource).Properties)
    .filter((policy) => isAttachedToRole(policy, roleLogicalId))
    .flatMap((policy) => policy.PolicyDocument.Statement)
    .filter((statement) => (statement.Effect ?? 'Allow') === 'Allow')
    .map((statement) => ({ actions: statementActions(statement), resource: JSON.stringify(statement.Resource),
      condition: statement.Condition }));
}

/** The DynamoDB statements of `statements` whose resource names `tableFragment` (a table's fixture id). */
export function dynamodbStatementsOn<T extends { actions: readonly string[]; resource: string }>(
  statements: readonly T[], tableFragment: string): T[] {
  return statements.filter((s) => s.actions.some((action) => action.startsWith('dynamodb:'))
    && s.resource.includes(tableFragment));
}

/** Sorted, de-duplicated Allow actions starting with `prefix` on resources naming `resourceFragment`. */
export function allowedActions(statements: NormalizedStatement[], prefix: string, resourceFragment: string): string[] {
  const actions = statements
    .filter((s) => s.effect === 'Allow' && s.resource.includes(resourceFragment))
    .flatMap((s) => s.actions)
    .filter((a) => a.startsWith(prefix));
  return [...new Set(actions)].sort(byCodeUnit);
}

/** IAM's glob (an ARN's or a StringLike's): `*` any run of characters, `?` one. Whether `pattern` matches `value`. */
export function globMatches(pattern: string, value: string): boolean {
  const escaped = pattern.replace(/[.+^${}()|[\]\\]/g, '\\$&').replaceAll('*', '.*').replaceAll('?', '.');
  return new RegExp(`^${escaped}$`).test(value);
}

const TrustPolicySchema = z.object({ Statement: z.array(z.looseObject({ Principal: z.unknown().optional() })) });

/** Every principal name a role's trust policy (`AssumeRolePolicyDocument`) names, whatever its kind (Service,
 *  Federated, AWS), one or a list. A name CloudFormation builds (an intrinsic) is listed as its JSON, so it equals no
 *  plain name. */
export function trustedPrincipals(document: unknown): string[] {
  return TrustPolicySchema.parse(document).Statement.flatMap(({ Principal }) => {
    if (typeof Principal === 'string') return [Principal];
    const kinds = z.record(z.string(), z.unknown()).safeParse(Principal);
    if (!kinds.success) return [];
    return Object.values(kinds.data).flatMap((names) => [names].flat())
      .map((name) => (typeof name === 'string' ? name : JSON.stringify(name)));
  });
}

/** Whether a trust policy names `principal` exactly (never a substring of the policy's JSON, which a longer or
 *  look-alike name would also contain). */
export function trustsPrincipal(document: unknown, principal: string): boolean {
  return trustedPrincipals(document).some((name) => name === principal);
}
