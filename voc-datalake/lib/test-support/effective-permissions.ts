/**
 * What a role may do, independent of how its statements are laid out across its policies: every (effect, action,
 * resource, condition) its attached policies hold, one entry each, sorted. Two layouts that give the same entries
 * allow and deny the same requests, so a test that pins the entries lets a refactor move a statement to another of
 * the role's policies, join statements that differ only by resource, action or key, or drop one another covers
 * exactly, and fails on any change of what is allowed (voc-retention, processing-stack-retention.test.ts).
 *
 * Expanded, because each splits without changing what IAM allows:
 * - `Action` and `Resource` lists: a statement allows a request when any of its actions and any of its resources
 *   match, so one entry per action and resource;
 * - the single-valued keys' lists, `dynamodb:LeadingKeys` and `s3:prefix`: a request of a single-item or Query/Scan
 *   action names one partition key (a Query its one partition) and a listing one prefix, so a statement over keys
 *   [A, B] allows exactly what one over [A] and one over [B] allow. Not for `Batch*`, whose request names every
 *   key of the batch: there `ForAllValues` over [A, B] allows a batch mixing A and B keys, which neither half does, so
 *   the list stays whole.
 * Every other condition stays as written, whole (an attribute list is a set every request must fit in: the union of
 * two lists allows more than the two statements). Each resource reference is shown by its logical id or export name.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { IamPolicySchema, IamStatementSchema, isAttachedToRole, rolePoliciesSchema, type IamStatement } from './iam-statements';
import { byCodeUnit } from '../utils/compare';

/** The condition keys a request carries one value of (see the module docstring). */
const SINGLE_VALUED_KEYS: ReadonlySet<string> = new Set(['dynamodb:LeadingKeys', 's3:prefix']);

const ConditionSchema = z.record(z.string(), z.record(z.string(), z.unknown()));
const RoleSchema = z.object({ Properties: rolePoliciesSchema(z.object({ Statement: z.array(IamStatementSchema) })) });

/** A resource reference shown by what it names: `<logical id>.Arn` or `<export name>`; any other value as JSON. */
function resourceLabel(resource: unknown): string {
  if (typeof resource === 'string') return resource;
  return JSON.stringify(resource)
    .replace(/\{"Fn::ImportValue":"[^"]*?:ExportsOutputFnGetAtt([A-Za-z0-9]+?)Arn[0-9A-F]{8}"\}/g, '<$1.Arn>')
    .replace(/\{"Fn::GetAtt":\["([A-Za-z0-9]+)","Arn"\]\}/g, '<$1.Arn>');
}

/** The condition with its one single-valued key's list split into one condition per value (none: itself). */
function splitConditions(action: string, condition: unknown): unknown[] {
  if (condition === undefined) return [undefined];
  const parsed = ConditionSchema.parse(condition);
  if (action.includes(':Batch')) return [parsed];
  for (const [operator, keys] of Object.entries(parsed)) {
    for (const [key, values] of Object.entries(keys)) {
      if (!SINGLE_VALUED_KEYS.has(key) || !Array.isArray(values)) continue;
      return values.map((value: unknown) => ({ ...parsed, [operator]: { ...keys, [key]: value } }));
    }
  }
  return [parsed];
}

/** A JSON value with every object's keys sorted, so equal conditions print alike. */
function canonical(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(canonical);
  if (value === null || typeof value !== 'object') return value;
  return Object.fromEntries(Object.entries(value).sort(([a], [b]) => byCodeUnit(a, b))
    .map(([key, inner]) => [key, canonical(inner)]));
}

/** One statement's entries. */
function entriesOf(statement: IamStatement): string[] {
  const effect = statement.Effect ?? 'Allow';
  const actions = [statement.Action].flat();
  const resources = [statement.Resource].flat();
  return actions.flatMap((action) => resources.flatMap((resource) => splitConditions(action, statement.Condition)
    .map((condition) => JSON.stringify([effect, action, resourceLabel(resource), canonical(condition) ?? null]))));
}

/**
 * The role `roleIdPattern` names (a logical id pattern matching one role): the entries of its own inline policies,
 * of every `AWS::IAM::Policy` and `AWS::IAM::ManagedPolicy` attached to it, and one `managed <arn>` entry per managed
 * policy it attaches by ARN (another stack's, whose statements are not in the template), sorted, each once.
 */
export function effectivePermissions(template: Template, roleIdPattern: RegExp): string[] {
  const roles = Object.entries(template.findResources('AWS::IAM::Role')).filter(([id]) => roleIdPattern.test(id));
  if (roles.length !== 1) throw new Error(`expected one role matching ${String(roleIdPattern)}, got ${roles.length}`);
  const [roleId, role] = roles[0] ?? [];
  const properties = RoleSchema.parse(role).Properties;
  const own = (properties.Policies ?? []).flatMap(({ PolicyDocument }) => PolicyDocument.Statement);
  const attached = ['AWS::IAM::Policy', 'AWS::IAM::ManagedPolicy'].flatMap((type) =>
    Object.values(template.findResources(type)).map((resource) => IamPolicySchema.parse(resource).Properties)
      .filter((policy) => roleId !== undefined && isAttachedToRole(policy, roleId)).flatMap((policy) => policy.PolicyDocument.Statement));
  const statements = [...own, ...attached];
  const byArn = (properties.ManagedPolicyArns ?? []).map((arn) => `managed ${resourceLabel(arn)}`);
  return [...new Set([...statements.flatMap(entriesOf), ...byArn])].sort(byCodeUnit);
}
