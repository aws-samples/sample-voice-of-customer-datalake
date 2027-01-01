/**
 * Test support (8.00.00, stream A5): what an engineering role of the default app synth may do on voc-engineering, read
 * from every policy it holds as it deploys: its own policies in VocProcessingStack (the inline one, the overflow ones
 * CDK splits it into, a shared managed policy attached to it) and its writes policy in VocCoreStack
 * (lib/stacks/engineering-core-writes.ts, attached from the role's side). For lib/stacks/engineering-core-writes.test.ts
 * and the run history's grants.
 *
 * A small evaluator, enough for these roles' statements: an action is allowed on a partition key when an Allow names
 * the action (or `dynamodb:*`) on the table and its `dynamodb:LeadingKeys` condition, if any, matches the key; it is
 * denied when a Deny on the table names it and every key condition the Deny has holds for the key (`ForAnyValue:
 * StringLike` a pattern matches, `ForAnyValue:StringNotLike` / `StringNotEquals` none does). A statement with any other
 * condition on the key, or a NotAction, fails the read rather than guess.
 */
import { z } from 'zod';

import { IamStatementSchema } from './iam-statements';

type Statement = z.infer<typeof IamStatementSchema>;

const ResourcesSchema = z.record(z.string(), z.looseObject({ Type: z.string(), Properties: z.looseObject({}).optional() }));
const PolicyPropertiesSchema = z.looseObject({
  Roles: z.array(z.unknown()).optional(),
  PolicyDocument: z.looseObject({ Statement: z.array(z.looseObject({}).pipe(IamStatementSchema)) }),
});
const RoleSchema = z.looseObject({ ManagedPolicyArns: z.array(z.unknown()).optional() });
const OutputsSchema = z.record(z.string(), z.looseObject({
  Value: z.unknown(), Export: z.looseObject({ Name: z.string() }).optional() }));

/** A synthesized app, as lib/test-support/synth-app.ts gives it. */
export interface SynthedApp { template(stackName: string): Record<string, unknown> }

const PROCESSING = 'VocProcessingStack';
const CORE = 'VocCoreStack';
/** The engineering table's ARN, as any of these statements names it (a GetAtt in VocCoreStack, an import elsewhere). */
const TABLE = /EngineeringTable[0-9A-F]{8}/;

function resourcesOf(app: SynthedApp, stack: string): z.infer<typeof ResourcesSchema> {
  return ResourcesSchema.parse(app.template(stack).Resources ?? {});
}

/** The logical id of the one VocProcessingStack role whose id starts with `rolePrefix`. */
export function roleId(app: SynthedApp, rolePrefix: string): string {
  const ids = Object.entries(resourcesOf(app, PROCESSING))
    .filter(([id, resource]) => resource.Type === 'AWS::IAM::Role' && id.startsWith(rolePrefix)).map(([id]) => id);
  if (ids.length !== 1) throw new Error(`${rolePrefix}: ${ids.length} roles`);
  return ids[0] ?? '';
}

/** The statements of the VocProcessingStack policies attached to the role `id` by their `Roles`. */
export function processingStatementsOf(app: SynthedApp, id: string): Statement[] {
  return Object.values(resourcesOf(app, PROCESSING))
    .filter((resource) => ['AWS::IAM::Policy', 'AWS::IAM::ManagedPolicy'].includes(resource.Type))
    .map((resource) => PolicyPropertiesSchema.parse(resource.Properties))
    .filter((properties) => JSON.stringify(properties.Roles ?? []).includes(`{"Ref":"${id}"}`))
    .flatMap((properties) => properties.PolicyDocument.Statement);
}

/** The statements of the VocCoreStack policies the role `id` attaches (its `ManagedPolicyArns`' imports), by policy. */
export function corePoliciesOf(app: SynthedApp, id: string): Map<string, Statement[]> {
  const role = RoleSchema.parse(resourcesOf(app, PROCESSING)[id]?.Properties ?? {});
  const imported = new Set((role.ManagedPolicyArns ?? []).flatMap((arn) => {
    const name = z.object({ 'Fn::ImportValue': z.string() }).safeParse(arn);
    return name.success ? [name.data['Fn::ImportValue']] : [];
  }));
  const outputs = OutputsSchema.parse(app.template(CORE).Outputs ?? {});
  const core = resourcesOf(app, CORE);
  const out = new Map<string, Statement[]>();
  for (const output of Object.values(outputs)) {
    if (output.Export === undefined || !imported.has(output.Export.Name)) continue;
    const ref = z.object({ Ref: z.string() }).safeParse(output.Value);
    const policy = ref.success ? core[ref.data.Ref] : undefined;
    if (policy?.Type === 'AWS::IAM::ManagedPolicy' && ref.success) {
      out.set(ref.data.Ref, PolicyPropertiesSchema.parse(policy.Properties).PolicyDocument.Statement);
    }
  }
  return out;
}

/** Every statement the role `id` holds, wherever it deploys. */
export function allStatementsOf(app: SynthedApp, id: string): Statement[] {
  return [...processingStatementsOf(app, id), ...[...corePoliciesOf(app, id).values()].flat()];
}

/** IAM's StringLike of one key. */
function like(pattern: string, key: string): boolean {
  const source = pattern.replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\?/g, '.');
  return new RegExp(`^${source}$`).test(key);
}

const actions = (statement: Statement): string[] => [statement.Action].flat();
const onTable = (statement: Statement): boolean => TABLE.test(JSON.stringify(statement.Resource ?? ''));
const KEY_OPERATORS: ReadonlySet<string> = new Set(['ForAllValues:StringLike', 'ForAnyValue:StringLike',
  'ForAnyValue:StringNotLike', 'ForAnyValue:StringNotEquals']);
/** Condition keys of a statement that do not bear on the partition key (the attributes a write names, a projection). */
const OTHER_KEYS = new Set(['dynamodb:Attributes', 'dynamodb:Select', 'dynamodb:ReturnValues']);

/** The key conditions of a statement, by operator; the read fails on one it cannot judge. */
function keyConditions(statement: Statement): Map<string, string[]> {
  const out = new Map<string, string[]>();
  const condition = z.record(z.string(), z.record(z.string(), z.union([z.string(), z.array(z.string())])))
    .parse(statement.Condition ?? {});
  for (const [operator, keys] of Object.entries(condition)) {
    for (const [name, value] of Object.entries(keys)) {
      if (OTHER_KEYS.has(name) || (operator === 'Null' && name === 'dynamodb:LeadingKeys')) continue;
      if (name !== 'dynamodb:LeadingKeys' || !KEY_OPERATORS.has(operator)) {
        throw new Error(`a condition this read cannot judge: ${operator} ${name}`);
      }
      out.set(operator, [value].flat());
    }
  }
  return out;
}

/** Whether every key condition of `statement` holds for the one partition key `key` (a negated operator: no pattern
 *  matches it; StringNotEquals compares as StringNotLike would for these exact keys). */
function matches(statement: Statement, key: string): boolean {
  return [...keyConditions(statement)].every(([operator, patterns]) => {
    const any = patterns.some((pattern) => like(pattern, key));
    return operator.includes('Not') ? !any : any;
  });
}

const names = (statement: Statement, action: string): boolean =>
  actions(statement).some((named) => named === action || named === 'dynamodb:*');

/** Whether `statements` let `action` on voc-engineering reach the partition `key` (an Allow, and no Deny). */
export function mayOnEngineering(statements: readonly Statement[], action: string, key: string): boolean {
  const applies = (effect: string) => statements.filter((statement) => (statement.Effect ?? 'Allow') === effect
    && onTable(statement) && names(statement, action) && matches(statement, key));
  return applies('Allow').length > 0 && applies('Deny').length === 0;
}

/** The Allows of `statements` that write voc-engineering (a put, an update, a delete, a batch). */
export function engineeringWrites(statements: readonly Statement[]): Statement[] {
  return statements.filter((statement) => (statement.Effect ?? 'Allow') === 'Allow' && onTable(statement)
    && actions(statement).some((action) => /^dynamodb:(PutItem|UpdateItem|DeleteItem|BatchWriteItem|\*)$/.test(action)));
}
