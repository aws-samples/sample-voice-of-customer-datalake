/**
 * Exact DynamoDB WRITE grants (owner decision, wave C: no role holds a delete it does not use).
 *
 * `grantReadWriteData` hands a role all four write actions (PutItem, UpdateItem, DeleteItem, BatchWriteItem)
 * whatever its code calls, so a read-mostly API could delete rows it never touches, and `grantReadData` every read,
 * a Scan and the stream reads included. These helpers grant ONLY the reads ({@link grantExactReads}, 8.00.00, G148:
 * no role holds `grantReadData` any more) and the write actions the role's handler calls, with the key actions a
 * write needs: CDK's write key actions, plus kms:Decrypt for the write-only helpers, which have no read half to
 * bring it.
 *
 * A role that must delete OPERATIONAL rows (a circuit-breaker row, a lock, a pointer, a form) in a table that also
 * holds customer or audit rows gets that delete pinned by `dynamodb:LeadingKeys` to those rows' partitions
 * ({@link grantKeyScopedWrites}), the pattern of lib/utils/cache-version-grants.ts. `ForAllValues` with a
 * DeleteItem / BatchWriteItem: every partition key the request names must match, and a write always names one
 * (https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/specifying-conditions.html).
 *
 * What each role keeps and why: lib/customer-data-deletes.test.ts (the whole-app inventory of deleters).
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

/** The DynamoDB item writes a role can be granted. */
export type TableWrite = 'PutItem' | 'UpdateItem' | 'DeleteItem' | 'BatchWriteItem';
/** The DynamoDB reads a role can be granted one by one (8.00.00, G148): the ones its code calls on that table. */
export type TableRead = 'GetItem' | 'Query' | 'BatchGetItem' | 'ConditionCheckItem' | 'Scan';

/** What `grantReadWriteData` adds on the table's KMS key for a write (aws-dynamodb perms.ts KEY_WRITE_ACTIONS). */
const KEY_WRITE_ACTIONS = ['kms:Encrypt', 'kms:ReEncrypt*', 'kms:GenerateDataKey*'] as const;
/**
 * The key actions a write-only grant needs: a write to a table encrypted with a customer-managed key also needs
 * kms:Decrypt (DynamoDB decrypts the table key for the caller). `grantReadWriteData` gets it from its read half; a
 * write-only role has no read half, so without it the first write fails ("not authorized to perform: kms:Decrypt"),
 * as the ModelPin custom resource did on every fresh deployment. CDK's write grant also adds kms:DescribeKey; a
 * write never calls it, so it stays out (exact grants: only what the role's calls need).
 */
export const KEY_ACTIONS_FOR_WRITE_ONLY_GRANT = [...KEY_WRITE_ACTIONS, 'kms:Decrypt'] as const;

/**
 * Grant `grantee` exactly `reads` on the table and its indexes, plus exactly `writes` (8.00.00, G148), instead of
 * `grantReadData`'s every read: a role whose code never scans holds no Scan (a whole table's read), none holds the
 * stream reads (GetRecords and GetShardIterator act on a stream's ARN only: on a table's and its indexes' they grant
 * nothing and only cost the role's inline quota) or a DescribeTable it
 * never calls. `table.grant` names the table and each of its indexes (lib/utils/exact-grants.ts makes `/index/*` one
 * ARN per index), so policy minimization folds a table's reads and writes into one statement. The table key's
 * `kms:Decrypt` (what `grantReadData` adds; its `kms:DescribeKey` no read calls) and, with writes, CDK's write key
 * actions.
 */
export function grantExactReads(
  table: dynamodb.ITable, grantee: iam.IGrantable, reads: readonly TableRead[], writes: readonly TableWrite[] = [],
): void {
  if (reads.length === 0) throw new Error('grantExactReads: name at least one read (a write-only role: grantWrites)');
  table.grant(grantee, ...reads.map((read) => `dynamodb:${read}`), ...writes.map((write) => `dynamodb:${write}`));
  table.encryptionKey?.grant(grantee, 'kms:Decrypt', ...(writes.length > 0 ? KEY_WRITE_ACTIONS : []));
}

/**
 * The same reads as {@link grantExactReads}, as a statement for a customer-managed policy (8.00.00, G148): on the table
 * and its indexes (`<table>/index/*`, which lib/utils/exact-grants.ts makes one ARN per index of that table, none for a
 * table without one), and no key action: the role the policy is attached to holds the table key's own.
 */
export function exactReadStatement(table: dynamodb.ITable, reads: readonly TableRead[]): iam.PolicyStatement {
  if (reads.length === 0) throw new Error('exactReadStatement: name at least one read');
  return new iam.PolicyStatement({
    actions: reads.map((read) => `dynamodb:${read}`),
    resources: [table.tableArn, `${table.tableArn}/index/*`],
  });
}

/** A projected Query: a Query on `resource`, of `partitions` and `attributes` only (the adoption rollup's reads, the
 *  counters' daily check's listing read, the retention worker's engineering reads). */
export function projectedQuery(sid: string, resource: string, partitions: string[], attributes: string[]): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid,
    actions: ['dynamodb:Query'],
    resources: [resource],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': attributes },
      // Without it a Query that names no attribute would pass the ForAllValues test above and read whole rows.
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    },
  });
}

/** The condition keys a projected GetItem may require present (`Null: false`): a request without them is refused. */
type ProjectedReadKey = 'dynamodb:LeadingKeys' | 'dynamodb:Attributes';

/** A projected GetItem: a GetItem on `resource`, of `partitions` and `attributes` only (the PRD run's project check,
 *  the App tokens' removed marks). `required` are the keys a request must carry: ForAllValues passes a request that
 *  carries none vacuously, so without them it would read whole rows. */
export function projectedGetItem(sid: string, resource: string, partitions: readonly string[],
  attributes: readonly string[], required: readonly ProjectedReadKey[]): iam.PolicyStatement {
  if (required.length === 0) throw new Error('projectedGetItem: require at least dynamodb:Attributes');
  return new iam.PolicyStatement({
    sid,
    actions: ['dynamodb:GetItem'],
    resources: [resource],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...partitions] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...attributes] },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      Null: Object.fromEntries(required.map((key) => [key, 'false'])),
    },
  });
}

/** One Allow of `writes` on the table itself (never its indexes: a write names the table), plus the key actions. */
function addWriteStatement(
  table: dynamodb.ITable, grantee: iam.IGrantable, writes: readonly TableWrite[],
  conditions?: Record<string, Record<string, string[]>>,
): void {
  grantee.grantPrincipal.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: writes.map((write) => `dynamodb:${write}`),
    resources: [table.tableArn],
    conditions,
  }));
  table.encryptionKey?.grant(grantee, ...KEY_ACTIONS_FOR_WRITE_ONLY_GRANT);
}

/** Grant exactly `writes` on the table (no reads), with the key actions a write needs. */
export function grantWrites(table: dynamodb.ITable, grantee: iam.IGrantable, writes: readonly TableWrite[]): void {
  if (writes.length === 0) throw new Error('grantWrites: name at least one write');
  addWriteStatement(table, grantee, writes);
}

/**
 * Grant `writes` only on items whose partition key matches one of `partitions` (`StringLike`: `*` allowed),
 * with the key actions a write needs.
 */
export function grantKeyScopedWrites(
  table: dynamodb.ITable, grantee: iam.IGrantable, writes: readonly TableWrite[], partitions: readonly string[],
  attributes?: readonly string[],
  options: { noReturnValues?: boolean } = {},
): void {
  addWriteStatement(table, grantee, writes, keyScopedConditions(writes, partitions, attributes, options));
}

/**
 * The same Allow as {@link grantKeyScopedWrites}, as a statement for a customer-managed policy (the caller's role
 * holds the table key's actions itself): a role whose inline policy would pass its size quota keeps some of its
 * grants in a policy of their own.
 */
export function keyScopedWriteStatement(
  table: dynamodb.ITable, writes: readonly TableWrite[], partitions: readonly string[],
  attributes?: readonly string[],
  options: { noReturnValues?: boolean } = {},
): iam.PolicyStatement {
  return new iam.PolicyStatement({
    actions: writes.map((write) => `dynamodb:${write}`),
    resources: [table.tableArn],
    conditions: keyScopedConditions(writes, partitions, attributes, options),
  });
}

function keyScopedConditions(
  writes: readonly TableWrite[], partitions: readonly string[], attributes: readonly string[] | undefined,
  options: { noReturnValues?: boolean },
): Record<string, Record<string, string[]>> {
  if (writes.length === 0 || partitions.length === 0) throw new Error('grantKeyScopedWrites: name writes and partitions');
  // `attributes`: the only attribute names the request may touch (`dynamodb:Attributes`, the key's included), so an
  // update limited to one field cannot rewrite any other. `noReturnValues`: the request may ask for no returned values
  // (`dynamodb:ReturnValues` `NONE` when it names any), so a write limited to some attributes cannot read the whole row
  // back (`ALL_OLD`, `ALL_NEW`).
  return {
    'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...partitions] },
    ...(attributes ? { 'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...attributes] } } : {}),
    ...(options.noReturnValues ? { StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] } } : {}),
  };
}
