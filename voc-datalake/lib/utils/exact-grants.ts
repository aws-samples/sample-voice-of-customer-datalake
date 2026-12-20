/**
 * Exact grants: the CDK grant wildcards (cdk-nag `AwsSolutions-IAM5`) rewritten to the actions and index ARNs
 * the platform uses, on every identity policy of the app, in one place instead of at ~130 grant call sites.
 *
 * What it rewrites, in `Allow` statements only (a `Deny` keeps its wildcard: a narrower deny is weaker):
 *
 *   - `kms:GenerateDataKey*` → `kms:GenerateDataKey`; `kms:ReEncrypt*` → nothing. S3 SSE-KMS, SQS SSE-KMS and
 *     Secrets Manager need only `kms:GenerateDataKey` + `kms:Decrypt` from the caller (S3:
 *     https://docs.aws.amazon.com/AmazonS3/latest/API/API_CopyObject.html and
 *     https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html; SQS:
 *     https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-key-management.html;
 *     Secrets Manager: https://docs.aws.amazon.com/secretsmanager/latest/userguide/security-encryption.html). DynamoDB lists `kms:GenerateDataKeyWithoutPlaintext`, `kms:ReEncryptFrom` and
 *     `kms:ReEncryptTo` among the permissions it needs on a customer managed key
 *     (https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/encryption.usagenotes.html), so a policy that grants any
 *     `dynamodb:` action, or (7.619.00) is attached to a role another of whose policies does (a KMS grant CDK moved to
 *     the role's overflow policy), keeps exactly those, ONLY through DynamoDB (`kms:ViaService`
 *     `dynamodb.<region>.amazonaws.com`): the role itself cannot call them. The asymmetric data-key-pair
 *     variants (`kms:GenerateDataKeyPair*`) are dropped: no integrated service uses them for SSE.
 *   - S3 bucket grants: `s3:GetObject*` → `s3:GetObject` (GetObject, HeadObject, presigned GETs, ranged
 *     downloads and a copy source; no code reads a VersionId, a tag or an ACL), `s3:List*` → `s3:ListBucket`
 *     (ListObjectsV2, and a 404 rather than a 403 from HeadObject), `s3:DeleteObject*` → `s3:DeleteObject`
 *     (a role that deletes versions holds `s3:DeleteObjectVersion` explicitly: voc-retention under raw/, and the
 *     workspace deleters on their own prefixes, lib/utils/workspace-object-deletes.ts),
 *     `s3:GetBucket*` and `s3:Abort*` → nothing (no code calls a GetBucket* API or uploads in parts: every
 *     writer is a single PutObject or a presigned PUT). CDK-owned handlers that do need some of them are
 *     listed in {@link CDK_HANDLER_NEEDS}.
 *   - `<function arn>:*` next to `<function arn>` in a Lambda-only statement → dropped when the function has no
 *     version or alias in the app (lib/utils/unqualified-invoke.ts): every caller invokes it unqualified.
 *   - `<table arn>/index/*` → one `<table arn>/index/<name>` per GSI / LSI of THAT table, read from its
 *     CfnTable (the resource token is followed back through its Reference, so a cross-stack grant keeps its
 *     export). A resource whose table cannot be found is left as it is, so cdk-nag still reports it.
 *
 *   - every action of {@link DROPPED_ACTIONS} (`s3:PutObjectVersionTagging`, which grantPut carries) → removed from
 *     every Allow of a wrapped CfnPolicy, an explicit `addToPrincipalPolicy` grant of it included: no role here may
 *     tag a version (D1). A role's inline `Policies` (on its CfnRole) are not wrapped; lib/app-exact-grants.test.ts
 *     holds the whole app to it.
 *
 * How. Each CfnPolicy's document is wrapped at the END of the app (bin/voc-datalake.ts) in a resolvable that
 * renders the original L2 PolicyDocument (statement minimization, `@aws-cdk/aws-iam:minimizePolicies`, and
 * its post-processing still apply) and rewrites the rendered statements while their tokens are still
 * unresolved. A statement added to a wrapped policy after the call is rewritten too (the rewrite happens at
 * resolution); a policy CREATED after it is wrapped by its aspect at synthesis (7.618.00: CDK's overflow policies
 * of a role past IAM's inline size), but call it once every stack is built all the same: CDK creates a role's default
 * policy on its first grant. cdk-nag reads the same resolved document, so it sees the exact grants.
 */
import { AspectPriority, Aspects, Reference, Stack, Tokenization, type IResolvable, type IResolveContext } from 'aws-cdk-lib';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type { IConstruct } from 'constructs';
import { z } from 'zod';
import { withoutUnusedQualifierWildcards } from './unqualified-invoke';

/** What each grant wildcard this module replaces becomes, for every role. */
export const EXACT_ACTIONS = {
  'kms:GenerateDataKey*': ['kms:GenerateDataKey'],
  'kms:ReEncrypt*': [],
  's3:GetObject*': ['s3:GetObject'],
  's3:GetBucket*': [],
  's3:List*': ['s3:ListBucket'],
  's3:Abort*': [],
  's3:DeleteObject*': ['s3:DeleteObject'],
} satisfies Readonly<Record<string, readonly string[]>>;

/**
 * Exact actions a grant carries that no role here uses, removed from every wrapped policy: `s3:PutObjectVersionTagging`
 * (grantPut's): no code tags a version, and a version tagged with the export or the voice scratch tag would expire by
 * that tag's rule (D1; 7.594.00, beside the raw bucket's denies in core-buckets.ts).
 */
const DROPPED_ACTIONS: ReadonlySet<string> = new Set(['s3:PutObjectVersionTagging']);

/** The grant wildcards this module replaces. */
type GrantWildcard = keyof typeof EXACT_ACTIONS;

/** Actions a CDK handler needs beyond {@link EXACT_ACTIONS}, by the wildcard its grant used to carry them in. */
type GrantNeeds = Partial<Record<GrantWildcard, readonly string[]>>;

/** What each KMS wildcard keeps for a role that uses DynamoDB, callable only through DynamoDB. */
const DYNAMODB_KMS_ACTIONS: Readonly<Partial<Record<GrantWildcard, readonly string[]>>> = {
  'kms:GenerateDataKey*': ['kms:GenerateDataKeyWithoutPlaintext'],
  'kms:ReEncrypt*': ['kms:ReEncryptFrom', 'kms:ReEncryptTo'],
};

/**
 * CDK-owned Lambda handlers (matched by the construct id CDK gives the singleton function) and what their own
 * code calls beyond {@link EXACT_ACTIONS}. BucketDeployment (aws-s3-deployment bucket-deployment-handler):
 * `get_bucket_tagging` before a delete (s3:GetBucketTagging) and `aws s3 sync`, which uploads a file of 8 MB
 * or more in parts and aborts a failed one (s3:AbortMultipartUpload); s3:GetBucketLocation is kept because the
 * AWS CLI's region lookup is not ours to audit.
 */
const CDK_HANDLER_NEEDS: readonly { readonly idPrefix: string; readonly needs: GrantNeeds }[] = [
  {
    idPrefix: 'Custom::CDKBucketDeployment',
    needs: { 's3:GetBucket*': ['s3:GetBucketLocation', 's3:GetBucketTagging'], 's3:Abort*': ['s3:AbortMultipartUpload'] },
  },
];

const WILDCARDS = new Set<string>(Object.keys(EXACT_ACTIONS));
const isGrantWildcard = (action: string): action is GrantWildcard => WILDCARDS.has(action);
const INDEX_WILDCARD = '/index/*';

const StatementSchema = z.looseObject({
  Effect: z.string().optional(),
  Action: z.union([z.string(), z.array(z.string())]).optional(),
  Resource: z.unknown().optional(),
  Condition: z.unknown().optional(),
});
type Statement = z.infer<typeof StatementSchema>;
const IndexListSchema = z.array(z.looseObject({ indexName: z.string() })).optional();

const actionsOf = (statement: Statement): string[] =>
  typeof statement.Action === 'string' ? [statement.Action] : statement.Action ?? [];

/** The needs of the CDK handler `policy` belongs to, if any. */
const needsFor = (policy: IConstruct): GrantNeeds[] => policy.node.scopes.flatMap((scope) =>
  CDK_HANDLER_NEEDS.filter((entry) => scope.node.id.startsWith(entry.idPrefix)).map((entry) => entry.needs));

/** The exact actions replacing `actions`' wildcards; `extra` gets the DynamoDB-only KMS actions. */
function exactActions(actions: readonly string[], needs: readonly GrantNeeds[], extra: Set<string>): string[] {
  const out = new Set<string>();
  for (const action of actions) {
    if (DROPPED_ACTIONS.has(action)) continue;
    if (!isGrantWildcard(action)) {
      out.add(action);
      continue;
    }
    EXACT_ACTIONS[action].forEach((exact) => out.add(exact));
    needs.forEach((need) => need[action]?.forEach((exact) => out.add(exact)));
    DYNAMODB_KMS_ACTIONS[action]?.forEach((exact) => extra.add(exact));
  }
  return [...out];
}

/** The CfnTable a `<table arn>/index/*` string names, or undefined. */
function tableOf(resource: string): dynamodb.CfnTable | undefined {
  const fragments = Tokenization.reverseString(resource);
  if (fragments.length !== 2 || fragments.tokens.length !== 1) return undefined;
  const token = fragments.firstToken;
  if (!Reference.isReference(token) || !(token.target instanceof dynamodb.CfnTable)) return undefined;
  return token.target;
}

/** The index names of `table` (its GSIs, then its LSIs). */
function indexNames(table: dynamodb.CfnTable): string[] {
  const stack = Stack.of(table);
  return [table.globalSecondaryIndexes, table.localSecondaryIndexes]
    .flatMap((list) => IndexListSchema.parse(stack.resolve(list)) ?? [])
    .map((index) => index.indexName);
}

/**
 * A `<table arn>/index/*` string, or undefined. CDK's table grants hand the index ARN over as a Lazy (it is
 * `Aws.NO_VALUE` for a table without indexes), so a resource that is one bare token is resolved ONE level in
 * the current context: the result still carries the table ARN's token, never a resolved string.
 */
function indexWildcard(resource: unknown, context: IResolveContext): string | undefined {
  if (typeof resource !== 'string') return undefined;
  if (resource.endsWith(INDEX_WILDCARD)) return resource;
  const fragments = Tokenization.reverseString(resource);
  const token = fragments.firstToken;
  if (fragments.length !== 1 || token === undefined || Reference.isReference(token)) return undefined;
  const produced: unknown = token.resolve(context);
  return typeof produced === 'string' && produced.endsWith(INDEX_WILDCARD) ? produced : undefined;
}

/** `resource`, or one ARN per index of its table when it is a `<table arn>/index/*` wildcard. */
function exactResources(resource: unknown, context: IResolveContext): unknown {
  const wildcard = indexWildcard(resource, context);
  const table = wildcard === undefined ? undefined : tableOf(wildcard);
  if (wildcard === undefined || table === undefined) return resource;
  const prefix = wildcard.slice(0, -1);
  return indexNames(table).map((name) => `${prefix}${name}`);
}

function rewriteResource(resource: unknown, context: IResolveContext): unknown {
  if (!Array.isArray(resource)) {
    const exact = exactResources(resource, context);
    return Array.isArray(exact) && exact.length === 1 ? exact[0] : exact;
  }
  return resource.flatMap((entry) => {
    const exact = exactResources(entry, context);
    return Array.isArray(exact) ? exact : [exact];
  });
}

const isEmptyResource = (resource: unknown) => Array.isArray(resource) && resource.length === 0;

type RawStatement = Record<string, unknown>;
interface Rewritten { readonly statement: RawStatement | null; readonly dynamoKms: readonly string[] }

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

/** `raw` with Action and Resource replaced, every key in its place (an untouched template keeps its bytes). */
const withReplaced = (raw: RawStatement, action: unknown, resource: unknown): RawStatement =>
  Object.fromEntries(Object.entries(raw).map(([key, value]) => {
    if (key === 'Action') return [key, action];
    return key === 'Resource' ? [key, resource] : [key, value];
  }));

/** `resource` without the version/alias wildcards no caller can need (lib/utils/unqualified-invoke.ts). */
function withoutQualifierWildcards(resource: unknown, actions: readonly string[], root: IConstruct): unknown {
  if (!Array.isArray(resource)) return resource;
  const kept = withoutUnusedQualifierWildcards(resource, actions, root);
  return kept.length === 1 ? kept[0] : kept;
}

function rewriteStatement(
  raw: RawStatement, needs: readonly GrantNeeds[], context: IResolveContext, root: IConstruct,
): Rewritten {
  const parsed = StatementSchema.safeParse(raw);
  if (!parsed.success) return { statement: raw, dynamoKms: [] };
  const statement = parsed.data;
  if ((statement.Effect ?? 'Allow') !== 'Allow' || statement.Action === undefined) return { statement: raw, dynamoKms: [] };
  const extra = new Set<string>();
  const actions = exactActions(actionsOf(statement), needs, extra);
  const resource = withoutQualifierWildcards(rewriteResource(statement.Resource, context), actions, root);
  // A statement with a condition keeps it on what it grants; its DynamoDB extras would need both conditions.
  const dynamoKms = statement.Condition === undefined ? [...extra] : [];
  if (actions.length === 0 || isEmptyResource(resource)) return { statement: null, dynamoKms };
  const action = typeof statement.Action === 'string' && actions.length === 1 ? actions[0] : actions;
  const unchanged = JSON.stringify([action, resource]) === JSON.stringify([statement.Action, statement.Resource]);
  return { statement: unchanged ? raw : withReplaced(raw, action, resource), dynamoKms };
}

const usesDynamoDb = (statements: readonly unknown[]) => statements.some((raw) => {
  const parsed = StatementSchema.safeParse(raw);
  return parsed.success && (parsed.data.Effect ?? 'Allow') === 'Allow'
    && actionsOf(parsed.data).some((action) => action.startsWith('dynamodb:'));
});

/** An unconditioned Allow carrying a KMS wildcard that has DynamoDB-only actions ({@link DYNAMODB_KMS_ACTIONS}). */
const hasDynamoKmsWildcard = (raw: unknown): boolean => {
  const parsed = StatementSchema.safeParse(raw);
  return parsed.success && (parsed.data.Effect ?? 'Allow') === 'Allow' && parsed.data.Condition === undefined
    && actionsOf(parsed.data).some((action) => isGrantWildcard(action) && DYNAMODB_KMS_ACTIONS[action] !== undefined);
};

type IdentityPolicy = iam.CfnPolicy | iam.CfnManagedPolicy;
const isIdentityPolicy = (construct: IConstruct): construct is IdentityPolicy =>
  construct instanceof iam.CfnPolicy || construct instanceof iam.CfnManagedPolicy;

/** The roles `policy` is attached to, each as its reference resolves (`{"Ref":"<logical id>"}`). */
const rolesOf = (policy: IdentityPolicy): string[] => {
  // (a lazy list token, CDK's roles of the policy: resolved whole)
  const resolved: unknown = Stack.of(policy).resolve(policy.roles);
  return Array.isArray(resolved) ? resolved.map((role) => JSON.stringify(role)) : [];
};

/** A policy's document as written, before the rewrite (a wrapped one's original: resolving the wrapper would read its
 *  roles' policies again). */
const documentAsWritten = (policy: IdentityPolicy): unknown => {
  const document: unknown = policy.policyDocument;
  return document instanceof ExactGrantsDocument ? document.original : document;
};

/**
 * (7.619.00) Whether a role `policy` is attached to grants a `dynamodb:` action in any identity policy of its stack:
 * CDK's overflow (`<role>/OverflowPolicy<n>`) may take a table's KMS grant without the table's own statements, and the
 * role still reads the table through DynamoDB, which needs the DynamoDB-only KMS actions of its key.
 */
function rolesUseDynamoDb(policy: IConstruct): boolean {
  if (!isIdentityPolicy(policy)) return false;
  const roles = new Set(rolesOf(policy));
  if (roles.size === 0) return false;
  const stack = Stack.of(policy);
  return stack.node.findAll().some((other) => isIdentityPolicy(other) && other !== policy
    && Stack.of(other) === stack && rolesOf(other).some((role) => roles.has(role))
    && usesDynamoDbIn(stack.resolve(documentAsWritten(other))));
}

const usesDynamoDbIn = (document: unknown): boolean =>
  isRecord(document) && Array.isArray(document.Statement) && usesDynamoDb(document.Statement);

/** The rendered document with every grant wildcard replaced (see the module comment). */
function rewriteRenderedDocument(rendered: unknown, policy: IConstruct, context: IResolveContext): unknown {
  if (!isRecord(rendered) || !Array.isArray(rendered.Statement)) return rendered;
  const statements: unknown[] = rendered.Statement;
  const needs = needsFor(policy);
  // (the policy's own statements first; else any policy of the same roles, read only when this one has a KMS wildcard)
  const viaDynamoDb = usesDynamoDb(statements)
    || (statements.some(hasDynamoKmsWildcard) && rolesUseDynamoDb(policy));
  const out: unknown[] = [];
  for (const raw of statements) {
    if (!isRecord(raw)) {
      out.push(raw);
      continue;
    }
    const { statement: exact, dynamoKms } = rewriteStatement(raw, needs, context, policy.node.root);
    if (exact !== null) out.push(exact);
    if (viaDynamoDb && dynamoKms.length > 0) {
      out.push({
        Action: [...dynamoKms],
        Condition: { StringEquals: { 'kms:ViaService': `dynamodb.${Stack.of(policy).region}.amazonaws.com` } },
        Effect: 'Allow',
        Resource: raw.Resource,
      });
    }
  }
  return Object.fromEntries(Object.entries(rendered).map(([key, value]) => [key, key === 'Statement' ? out : value]));
}

/** A CfnPolicy document that renders the original and returns it with exact grants. */
class ExactGrantsDocument implements IResolvable {
  public readonly creationStack: string[] = [];

  constructor(readonly original: unknown, private readonly policy: IConstruct) {}

  public resolve(context: IResolveContext): unknown {
    return rewriteRenderedDocument(renderOriginal(this.original, context), this.policy, context);
  }

  public toString(): string {
    return 'ExactGrantsDocument';
  }
}

/** The original document rendered in `context` (its own post-processing is registered on that context). */
function renderOriginal(original: unknown, context: IResolveContext): unknown {
  return Tokenization.isResolvable(original) ? original.resolve(context) : original;
}

/** Wrap `construct`'s document when it is an identity policy not wrapped yet: a role's or user's policy (`CfnPolicy`)
 *  or a managed one (`CfnManagedPolicy`, CDK's `<role>/OverflowPolicy<n>` among them). */
function wrapIdentityPolicy(construct: IConstruct): void {
  if (!(construct instanceof iam.CfnPolicy || construct instanceof iam.CfnManagedPolicy)
    || construct.policyDocument instanceof ExactGrantsDocument) return;
  construct.policyDocument = new ExactGrantsDocument(construct.policyDocument, construct);
}

/**
 * Wrap every identity policy under `scope` (call it once, after every stack is built).
 *
 * (7.618.00) A role whose default policy grows past IAM's inline size is split by CDK at synthesis, in the role's
 * own mutating aspect, into managed policies created after this call: so an aspect wraps each policy the walk reaches
 * that is not wrapped yet, and a statement moved to an overflow policy keeps its exact grants (before, its
 * `kms:GenerateDataKey*` and `kms:ReEncrypt*` failed cdk-nag's AwsSolutions-IAM5 and stopped the deploy). The overflow
 * is a new child of its role, which the walk reaches after the role at any priority; the priority is
 * `AspectPriority.READONLY` (7.619.00) so that on one node the wrap comes after every other aspect, one that writes the
 * policy's document anew included (exact-grants.test.ts pins it).
 */
export function applyExactGrants(scope: IConstruct): void {
  scope.node.findAll().forEach(wrapIdentityPolicy);
  Aspects.of(scope).add({ visit: wrapIdentityPolicy }, { priority: AspectPriority.READONLY });
}
