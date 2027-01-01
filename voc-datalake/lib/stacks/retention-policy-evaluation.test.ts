/**
 * voc-retention's effective permissions (7.84.00). Every Allow and every Deny of the role (its inline policy and each
 * customer-managed policy attached to it, the audit-row guard's Denies included) evaluated together, an explicit Deny
 * winning, for each request of the list below: the audit puts, the deletes (DeleteItem, the participant erasure's
 * BatchWriteItem deletes, s3:DeleteObject and DeleteObjectVersion) and the updates, Queries and the directory read that
 * 7.84.00 moved into managed policies. The per-statement tests elsewhere leave the guard's Denies out; this one reads
 * them, so a Deny in one policy that cancels an Allow in another fails here. On the default build and the engineering
 * build, with the guard's own refusals (a change of an audit row, a forged audit put) checked too.
 *
 * The evaluator is IAM's for what these statements use: actions and resources as globs (`*` matching all), the
 * dynamodb:LeadingKeys and dynamodb:Attributes condition keys from the request, any other key as the request sends it
 * (`context`) and, when it sends none, as IAM treats a missing key (a negated operator, `…IfExists`, `Null: true` and
 * `ForAllValues` hold; any other fails). It refuses what it does not model: NotAction, NotResource, an unknown
 * operator, and a statement that limits the attributes of a request that lists none. Its own cases are at the end.
 */
import { describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { synthCoreTemplate } from '../test-support/core-stack-fixture';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import {
  IamPolicySchema, RawIamStatementSchema, evaluatedActions, globMatches, isAttachedToRole, managedPolicies,
} from '../test-support/iam-statements';
import { tablesOf } from '../test-support/table-keys';
import { findWorkerFunction } from '../test-support/worker-function';
import { CONVERSATION_FIELDS, CONVERSATION_KINDS } from './retention-review-copies';
import { AUDIT_ID_REPLACEMENT_ATTRIBUTES } from '../utils/audit-row-guard';

const WS = `ws_${'A'.repeat(26)}`;

/** One request the worker's code sends: an action, on a table row (`table`, its partition key, the attributes it
 *  names) or on one of the table's indexes (`index`, then `key` is the index's partition key), a raw-bucket object
 *  (`object`) or another resource (`fragment` of its ARN's token), with any other condition key it sends
 *  (`context`). */
interface Request {
  readonly what: string;
  readonly action: string;
  readonly table?: string;
  readonly index?: string;
  readonly key?: string;
  readonly attributes?: readonly string[];
  readonly object?: string;
  readonly fragment?: string;
  readonly context?: Readonly<Record<string, string>>;
}

/** A raw statement, as the evaluator reads it (NotAction and NotResource kept, to refuse them). */
const StatementSchema = RawIamStatementSchema;
type Statement = z.infer<typeof StatementSchema>;

/** Every statement of the retention role: its inline policy (and any split off it) and every managed policy attached. */
function retentionStatements(template: Template): Statement[] {
  const role = z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.string()]) })
    .parse(findWorkerFunction(template, 'voc-retention-').Role)['Fn::GetAtt'][0];
  const inline = Object.values(template.findResources('AWS::IAM::Policy'))
    .map((resource) => IamPolicySchema.parse(resource).Properties);
  return [...inline, ...managedPolicies(template)].filter((policy) => isAttachedToRole(policy, role))
    .flatMap((policy) => policy.PolicyDocument.Statement).map((statement) => StatementSchema.parse(statement));
}

const ConditionSchema = z.record(z.string(), z.record(z.string(), z.union([z.string(), z.array(z.string())])));
const NEGATED = /^(StringNot|ArnNot|NumericNotEquals|DateNotEquals)/;

/** Every VocCoreStack table's key attributes, and each of its indexes', by the table's logical id (7.610.00). With
 *  the engineering agents on, so the engineering build's tables are there too. */
function coreTableKeys(): ReturnType<typeof tablesOf> {
  return tablesOf([synthCoreTemplate({ engineeringAgents: true }).toJSON()]);
}

let tableKeys: ReturnType<typeof coreTableKeys> | undefined;

/** The key attributes DynamoDB counts in a request's `dynamodb:Attributes` beside the ones it names (7.610.00, the
 *  AWS rule: "all of the primary key and index key attributes for the table and any secondary indexes"): its table's
 *  keys, and for an index request that index's too. A table or an index this build does not hold throws, as the
 *  evaluator does on what it does not model: counting its keys as none would let a renamed table's request name its
 *  attributes alone, and an old grant pass again without a word. */
function keysOf(request: Request): string[] {
  tableKeys ??= coreTableKeys();
  // VocCoreStack names a table `<Name>Table<hash>` (the processing fixture's dependency stack, `<Name><hash>`).
  const table = [...tableKeys].find(([id]) => new RegExp(`^${request.table ?? '-'}(Table)?[0-9A-F]{8}$`).test(id))?.[1];
  if (table === undefined) throw new Error(`${request.what}: no table ${request.table ?? '(none)'} in VocCoreStack`);
  if (request.index === undefined) return [...table.keys];
  const index = table.indexes.get(request.index);
  if (index === undefined) throw new Error(`${request.what}: no index ${request.index} on ${request.table ?? '(none)'}`);
  return [...table.keys, ...index];
}

/** The values the request sends for a condition key (none: undefined). For `dynamodb:Attributes`, DynamoDB's rule:
 *  the attributes it names and every key attribute of its table and index (`keysOf`). */
function askedValues(conditionKey: string, request: Request): readonly string[] | undefined {
  if (conditionKey === 'dynamodb:LeadingKeys') return request.key === undefined ? undefined : [request.key];
  if (conditionKey === 'dynamodb:Attributes') {
    return request.attributes === undefined ? undefined : [...new Set([...request.attributes, ...keysOf(request)])];
  }
  const sent = request.context?.[conditionKey];
  return sent === undefined ? undefined : [sent];
}

/** An operator's set qualifier (`ForAllValues:`, `ForAnyValue:`, or none). */
function setOf(operator: string): 'all' | 'any' | 'single' {
  if (operator.startsWith('ForAllValues:')) return 'all';
  if (operator.startsWith('ForAnyValue:')) return 'any';
  return 'single';
}

/** IAM's answer for a key the request does not send. */
function holdsWhenMissing(operator: string, base: string, values: readonly string[]): boolean {
  if (operator.endsWith('IfExists') || setOf(operator) === 'all') return true;
  if (setOf(operator) === 'any') return false;
  if (base === 'Null') return values.includes('true');
  return NEGATED.test(base);
}

/** One value's test by a base operator (the ones these statements use; any other throws). */
function valueHolds(base: string, operator: string, values: readonly string[], value: string): boolean {
  switch (base) {
    case 'StringEquals': return values.includes(value);
    case 'StringLike': return values.some((pattern) => globMatches(pattern, value));
    case 'StringNotEquals': return !values.includes(value);
    case 'StringNotLike': return !values.some((pattern) => globMatches(pattern, value));
    default: throw new Error(`the evaluation does not know the operator ${operator}`);
  }
}

/** One operator's test of one condition key, IAM's way (the module docstring). */
export function holds(operator: string, conditionKey: string, values: readonly string[], request: Request): boolean {
  const asked = askedValues(conditionKey, request);
  const base = operator.replace(/^For(All|Any)Values?:/, '').replace(/IfExists$/, '');
  if (asked === undefined || asked.length === 0) return holdsWhenMissing(operator, base, values);
  if (base === 'Null') return values.includes('false');
  const test = (value: string): boolean => valueHolds(base, operator, values, value);
  return setOf(operator) === 'all' ? asked.every(test) : asked.some(test);
}

/** The index a resource element names (`<table arn>/index/<name>`, a glob such as `*` too), or undefined for any other
 *  resource: an index's ARN is never a table's rows, a table's never an index's. */
function indexOf(element: unknown): string | undefined {
  const parts = z.object({ 'Fn::Join': z.tuple([z.string(), z.array(z.unknown())]) }).safeParse(element);
  const last = parts.success ? parts.data['Fn::Join'][1].at(-1) : element;
  if (typeof last !== 'string' || !last.includes('/index/')) return undefined;
  return last.slice(last.indexOf('/index/') + '/index/'.length);
}

function resourceMatches(element: unknown, request: Request): boolean {
  if (element === '*') return true;
  const index = indexOf(element);
  // An index's ARN reaches the requests of that index only (7.93.00: the gap check's Query), a table's none of them.
  if (index === undefined) {
    if (request.index !== undefined) return false;
  } else if (request.index === undefined || !globMatches(index, request.index)) {
    return false;
  }
  const text = JSON.stringify(element);
  if (request.table !== undefined) return new RegExp(`${request.table}[0-9A-F]{8}`).test(text);
  if (request.object !== undefined) {
    const globs = [...text.matchAll(/"\/([^"]*)"/g)].flatMap((match) => match[1] ?? []);
    return text.includes('RawData') && globs.some((glob) => globMatches(glob, request.object ?? ''));
  }
  return request.fragment !== undefined && text.includes(request.fragment);
}

/** Whether `statement` applies to `request`: its action, its resource and every condition. */
export function applies(statement: Statement, request: Request): boolean {
  const actions = evaluatedActions(statement);
  if (!actions.some((action) => globMatches(action.toLowerCase(), request.action.toLowerCase()))) return false;
  if (![statement.Resource].flat().some((element) => resourceMatches(element, request))) return false;
  const tests = Object.entries(ConditionSchema.parse(statement.Condition ?? {})).flatMap(([operator, keys]) =>
    Object.entries(keys).map(([conditionKey, value]) => ({ operator, conditionKey, values: [value].flat() })));
  const others = tests.filter((test) => test.conditionKey !== 'dynamodb:Attributes');
  if (!others.every((test) => holds(test.operator, test.conditionKey, test.values, request))) return false;
  const limits = tests.filter((test) => test.conditionKey === 'dynamodb:Attributes');
  if (limits.length > 0 && request.attributes === undefined) {
    // Everything else of the statement applies: the request must say which attributes it names.
    throw new Error(`${request.what}: ${statement.Sid ?? 'a statement'} limits the attributes, and the request lists none`);
  }
  return limits.every((test) => holds(test.operator, test.conditionKey, test.values, request));
}

/** IAM's answer: how many Allows apply, and the Denies that apply (an explicit Deny wins). */
export function evaluate(statements: Statement[], request: Request): { allowedBy: number; deniedBy: string[] } {
  const matching = statements.filter((statement) => applies(statement, request));
  return {
    allowedBy: matching.filter((statement) => (statement.Effect ?? 'Allow') === 'Allow').length,
    deniedBy: matching.filter((statement) => statement.Effect === 'Deny').map((statement) => statement.Sid ?? '?'),
  };
}

const allowed = (answer: ReturnType<typeof evaluate>): boolean => answer.allowedBy > 0 && answer.deniedBy.length === 0;

const TOMBSTONE = ['pk', 'sk', 'legal_basis', 'actor', 'deleted_at'];
/** A prototype's pin form id (lambda/shared/prototype_pins.py `pin_form_id`: `pf_` and 16 hex). */
const PIN_FORM = 'pf_0123456789abcdef';
const DELETE_RECORD = ['pk', 'sk', 'kind', 'target', 'actor', 'reason', 'deleted_at'];
const NONE = { 'dynamodb:ReturnValues': 'NONE' };
const SPECIFIC = { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' };
/** (8.00.00, W7b) The morning briefs (lambda/jobs/retention/briefs.py, brief_backfill.py): for each review an erasure
 *  deletes, its mark put and its rows of the citation index read by Query, each brief row named read and redacted,
 *  then those index rows deleted; and the backfill's Scan of the table's keys alone, each brief row it finds read by
 *  key, its index rows put and the row marked. */
const BRIEF_PARTITIONS = ['BRIEF#sub-ana', 'BRIEFORG#0123456789abcdef01234567', `WS#${WS}#BRIEF`];
const CITATION_PARTITIONS = ['BRIEFCITE', `WS#${WS}#BRIEFCITE`];
const BRIEF_REQUESTS: readonly Request[] = [
  ...CITATION_PARTITIONS.flatMap((key): Request[] => [
    { what: `an erasure's mark in ${key}`, action: 'dynamodb:PutItem', table: 'Aggregates', key },
    { what: `a review's index rows in ${key}`, action: 'dynamodb:Query', table: 'Aggregates', key },
    { what: `a review's index row's delete in ${key}`, action: 'dynamodb:DeleteItem', table: 'Aggregates', key },
  ]),
  ...BRIEF_PARTITIONS.flatMap((key): Request[] => [
    { what: `a brief row of ${key}`, action: 'dynamodb:GetItem', table: 'Aggregates', key,
      attributes: ['pk', 'sk', 'cards', 'headline', 'summary', 'generated_at', 'erased_evidence'] },
    { what: `a brief's redaction in ${key}`, action: 'dynamodb:UpdateItem', table: 'Aggregates', key,
      attributes: ['pk', 'sk', 'cards', 'headline', 'summary', 'erased_evidence'] },
  ]),
  { what: 'the backfill\'s keys-only Scan', action: 'dynamodb:Scan', table: 'Aggregates', attributes: ['pk', 'sk'],
    context: SPECIFIC },
];
/** (8.00.00, W7b) An erasure by email deletes the person's own conversations and personal memories
 *  (lambda/jobs/retention/person_own_data.py): a keys-only Query of each partition, each row's delete, and in a
 *  workspace their row in its list of conversation owners. */
const PERSON = '00000000-0000-4000-8000-000000000001';
const PERSON_OWN_REQUESTS: readonly Request[] = [
  ...[`USER#${PERSON}`, `WS#${WS}#USER#${PERSON}`].flatMap((key): Request[] => [
    { what: `the conversations' keys of ${key}`, action: 'dynamodb:Query', table: 'Conversations', key,
      attributes: ['pk', 'sk', ...CONVERSATION_FIELDS], context: SPECIFIC },
    { what: `a conversation's delete in ${key}`, action: 'dynamodb:DeleteItem', table: 'Conversations', key },
  ]),
  { what: 'their row in a workspace\'s owner list', action: 'dynamodb:DeleteItem', table: 'Conversations',
    key: `WS#${WS}#CONVERSANTS` },
  ...[`MEM#user#${PERSON}`, `WS#${WS}#MEM#user#${PERSON}`].flatMap((key): Request[] => [
    { what: `the memories' keys of ${key}`, action: 'dynamodb:Query', table: 'Memory', key,
      attributes: ['pk', 'sk', 'cited_feedback_ids'], context: SPECIFIC },
    { what: `a personal memory's delete in ${key}`, action: 'dynamodb:DeleteItem', table: 'Memory', key },
  ]),
];
/** Never the company memory, a memory's audit events, a whole conversation partition read without a projection. */
const PERSON_OWN_REFUSED: readonly Request[] = [
  { what: 'the company memory\'s delete', action: 'dynamodb:DeleteItem', table: 'Memory', key: 'MEM#company' },
  { what: 'a workspace\'s company memory\'s delete', action: 'dynamodb:DeleteItem', table: 'Memory',
    key: `WS#${WS}#MEM#company` },
  { what: 'a memory event\'s delete', action: 'dynamodb:DeleteItem', table: 'Memory', key: 'MEMEVT#mem_1' },
  { what: 'a conversation read whole', action: 'dynamodb:Query', table: 'Conversations', key: `USER#${PERSON}` },
  // (the PR #606 review) a Select of SPECIFIC_ATTRIBUTES alone admitted any projection: a memory's text and embedding
  { what: 'a personal memory\'s text and embedding', action: 'dynamodb:Query', table: 'Memory', key: `MEM#user#${PERSON}`,
    attributes: ['pk', 'sk', 'statement', 'embedding'], context: SPECIFIC },
  { what: 'a Scan of the conversations', action: 'dynamodb:Scan', table: 'Conversations' },
];
/** (8.00.00, W7b item 6) Other people's conversations and memories citing an erased review (review_reach.py,
 *  review_backfill.py, memory_sources.py): the index's marks, Queries and deletes; the kind and status indexes read for
 *  keys; each conversation, memory and cursor read by key and rewritten of its fields only; the chat records' Scan of
 *  their keys alone. */
const CONVERSATION_READ = ['pk', 'sk', 'updated_at', 'erased_evidence', ...CONVERSATION_FIELDS];
const MEMORY_REDACTION = ['pk', 'sk', 'statement', 'search_text', 'embedding', 'erased_evidence', 'citations_indexed',
  'cited_feedback_ids'];
const REVIEW_COPIES_REQUESTS: readonly Request[] = [
  ...['CONVCITE', `WS#${WS}#CONVCITE`, 'MEMCITE', `WS#${WS}#MEMCITE`].flatMap((key): Request[] => [
    'dynamodb:PutItem', 'dynamodb:Query', 'dynamodb:BatchGetItem'].map((action) => ({
    what: `${action} of the citation index in ${key}`, action, table: 'Aggregates', key }))),
  ...CONVERSATION_KINDS.map((key): Request => ({ what: `the ${key} conversations' keys`, action: 'dynamodb:Query',
    table: 'Conversations', index: 'gsi1-by-kind-updated-at', key, attributes: ['pk', 'sk', 'updated_at'],
    context: SPECIFIC })),
  ...[`USER#${PERSON}`, `WS#${WS}#USER#${PERSON}`].flatMap((key): Request[] => [
    { what: `a conversation of ${key}`, action: 'dynamodb:GetItem', table: 'Conversations', key,
      attributes: CONVERSATION_READ },
    { what: `a conversation's redaction in ${key}`, action: 'dynamodb:UpdateItem', table: 'Conversations', key,
      attributes: CONVERSATION_READ, context: NONE },
    { what: `a chat record's kind in ${key}`, action: 'dynamodb:UpdateItem', table: 'Conversations', key,
      attributes: ['pk', 'kind'] },
  ]),
  { what: 'the chat records\' keys-only Scan', action: 'dynamodb:Scan', table: 'Conversations',
    attributes: ['pk', 'sk', 'kind'], context: SPECIFIC },
  // (8.00.00, G98) A workspace erasure's own pass (review_backfill.py `_owners_page`): its owner list for keys, then each
  // owner's conversations updated since the last pass, keys and `updated_at` (seen live: AccessDenied on this Query).
  { what: 'a workspace\'s owner list, keys', action: 'dynamodb:Query', table: 'Conversations',
    key: `WS#${WS}#CONVERSANTS`, attributes: ['pk', 'sk'], context: SPECIFIC },
  { what: 'a workspace owner\'s conversations updated since', action: 'dynamodb:Query', table: 'Conversations',
    key: `WS#${WS}#USER#${PERSON}`, attributes: ['pk', 'sk', 'updated_at'], context: SPECIFIC },
  ...['MEMSTATUS#company#active', `WS#${WS}#MEMSTATUS#personal#archived`].map((key): Request => ({
    what: `the memories' keys of ${key}`, action: 'dynamodb:Query', table: 'Memory', index: 'gsi1-by-memory-status',
    key, attributes: ['pk', 'sk'], context: SPECIFIC })),
  ...['MEM#company', `WS#${WS}#MEM#user#${PERSON}`].flatMap((key): Request[] => [
    { what: `a memory of ${key}`, action: 'dynamodb:GetItem', table: 'Memory', key,
      attributes: ['pk', 'sk', 'sources', 'citations_indexed', 'statement', 'updated_at', 'erased_evidence'] },
    { what: `a memory's redaction in ${key}`, action: 'dynamodb:UpdateItem', table: 'Memory', key,
      attributes: MEMORY_REDACTION, context: NONE },
  ]),
  ...['MEMCURSOR', `WS#${WS}#MEMCURSOR`].map((key): Request => ({ what: `a session's cursor in ${key}`,
    action: 'dynamodb:GetItem', table: 'Memory', key, attributes: ['owner_sub'] })),
];
/** Never another person's conversation or memory deleted, a memory's events touched, a conversation's other fields
 *  rewritten, or the chat records' Scan reading a row's content. */
const REVIEW_COPIES_REFUSED: readonly Request[] = [
  // (the PR #606 review) the index walks read keys alone: never a memory's text, never a conversation's messages
  { what: 'a memory\'s text by its status index', action: 'dynamodb:Query', table: 'Memory', index: 'gsi1-by-memory-status',
    key: 'MEMSTATUS#company#active', attributes: ['pk', 'sk', 'statement', 'embedding'], context: SPECIFIC },
  { what: 'a conversation\'s messages by its kind index', action: 'dynamodb:Query', table: 'Conversations',
    index: 'gsi1-by-kind-updated-at', key: 'assistant', attributes: ['pk', 'sk', 'messages_json'], context: SPECIFIC },
  { what: 'a memory\'s delete in the company memory', action: 'dynamodb:DeleteItem', table: 'Memory', key: 'MEM#company' },
  { what: 'a memory event\'s rewrite', action: 'dynamodb:UpdateItem', table: 'Memory', key: 'MEMEVT#mem_1',
    attributes: MEMORY_REDACTION, context: NONE },
  { what: 'a memory\'s supporters rewritten', action: 'dynamodb:UpdateItem', table: 'Memory', key: 'MEM#company',
    attributes: ['pk', 'sk', 'supporter_set'], context: NONE },
  { what: 'a conversation\'s run rewritten', action: 'dynamodb:UpdateItem', table: 'Conversations',
    key: `USER#${PERSON}`, attributes: ['pk', 'sk', 'run_status'], context: NONE },
  { what: 'a conversation read back whole by its redaction', action: 'dynamodb:UpdateItem', table: 'Conversations',
    key: `USER#${PERSON}`, attributes: CONVERSATION_READ, context: { 'dynamodb:ReturnValues': 'ALL_NEW' } },
  { what: 'the chat records\' Scan of their messages', action: 'dynamodb:Scan', table: 'Conversations',
    attributes: ['pk', 'sk', 'kind', 'messages'], context: SPECIFIC },
  // (8.00.00, G98) the owners' pass reads a workspace's partitions only, and never a conversation's messages there
  { what: 'the deployment\'s conversations updated since', action: 'dynamodb:Query', table: 'Conversations',
    key: `USER#${PERSON}`, attributes: ['pk', 'sk', 'updated_at'], context: SPECIFIC },
  { what: 'a workspace owner\'s messages by the owners\' pass', action: 'dynamodb:Query', table: 'Conversations',
    key: `WS#${WS}#USER#${PERSON}`, attributes: ['pk', 'sk', 'updated_at', 'run_status'], context: SPECIFIC },
  ...['CONVCITE', 'MEMCITE'].map((key): Request => ({ what: `a delete in the citation index ${key}`,
    action: 'dynamodb:DeleteItem', table: 'Aggregates', key })),
];
/** A brief row is redacted, never deleted; a Scan of the table reads its keys alone. */
const BRIEFS_REFUSED: readonly Request[] = [...BRIEF_PARTITIONS.flatMap((key): Request[] =>
  ['dynamodb:DeleteItem', 'dynamodb:BatchWriteItem'].map((action) => ({
    what: `${action} of a brief in ${key}`, action, table: 'Aggregates', key }))),
  { what: 'a Scan reading the briefs\' cards', action: 'dynamodb:Scan', table: 'Aggregates',
    attributes: ['pk', 'sk', 'cards'], context: SPECIFIC }];
/** The requests the worker's code makes on every build. */
const EVERY_BUILD: readonly Request[] = [
  { what: 'a feedback item', action: 'dynamodb:DeleteItem', table: 'Feedback', key: 'SOURCE#web' },
  { what: 'a workspace feedback item', action: 'dynamodb:DeleteItem', table: 'Feedback', key: `WS#${WS}#SOURCE#web` },
  { what: 'an item\'s tombstone', action: 'dynamodb:PutItem', table: 'Aggregates', key: 'AUDIT#tombstone#web' },
  { what: 'the run\'s audit row', action: 'dynamodb:PutItem', table: 'Aggregates', key: 'AUDIT#retention' },
  { what: 'a form test response', action: 'dynamodb:DeleteItem', table: 'Aggregates', key: 'FEEDBACK_FORM_TEST' },
  // (8.00.00, G177) a deleted pending review's registry row, the deployment's and a workspace's
  { what: 'a pending review\'s registry row', action: 'dynamodb:DeleteItem', table: 'Aggregates', key: 'ENRICH_PENDING' },
  { what: 'a workspace pending review\'s registry row', action: 'dynamodb:DeleteItem', table: 'Aggregates',
    key: `WS#${WS}#ENRICH_PENDING` },
  { what: 'a Radar review', action: 'dynamodb:DeleteItem', table: 'Radar', key: 'BRAND#acme' },
  { what: 'a re-keyed +1', action: 'dynamodb:PutItem', table: 'FeatureRequests', key: 'FR#fr_1' },
  { what: 'an erased +1', action: 'dynamodb:DeleteItem', table: 'FeatureRequests', key: 'FR#fr_1' },
  // 7.84.00's reads policy: the boards' reads and update, the memberships', the participants' update.
  { what: 'a board request\'s de-identification', action: 'dynamodb:UpdateItem', table: 'FeatureRequests', key: 'FR#fr_1' },
  { what: 'a board request\'s +1s', action: 'dynamodb:Query', table: 'FeatureRequests', key: 'FR#fr_1' },
  { what: 'the boards\' scan', action: 'dynamodb:Scan', table: 'FeatureRequests' },
  { what: 'the memberships\' scan', action: 'dynamodb:Scan', table: 'Workspaces' },
  { what: 'a membership\'s de-identification', action: 'dynamodb:UpdateItem', table: 'Workspaces', key: `WS#${WS}`,
    attributes: ['pk', 'sk', 'email', 'name'], context: NONE },
  { what: 'the workspace listing', action: 'dynamodb:Query', table: 'Workspaces', key: 'WORKSPACES' },
  // (8.00.00) A workspace erasure job's review lists, in the workspace's own audit (lambda/jobs/retention/
  // review_lists.py): a put on a new key, no Deny of the reads' or the migration's policy cancelling it.
  { what: 'a workspace job\'s review lists', action: 'dynamodb:PutItem', table: 'Workspaces', key: `AUDIT#WS#${WS}` },
  // (8.00.00, G104) a +1 delete record's email-derived id replaced, the deployment's record and a workspace's copy
  // (lambda/jobs/retention/support_audit_ids.py): the one change of an audit row the guard lets through.
  { what: 'a +1 record\'s id replaced', action: 'dynamodb:UpdateItem', table: 'FeatureRequests', key: 'AUDIT#delete',
    attributes: AUDIT_ID_REPLACEMENT_ATTRIBUTES, context: NONE },
  { what: 'a +1 record copy\'s id replaced', action: 'dynamodb:UpdateItem', table: 'Workspaces', key: `AUDIT#WS#${WS}`,
    attributes: AUDIT_ID_REPLACEMENT_ATTRIBUTES, context: NONE },
  { what: 'the +1 records\' page', action: 'dynamodb:Query', table: 'FeatureRequests', key: 'AUDIT#delete' },
  { what: 'a participant\'s lists', action: 'dynamodb:UpdateItem', table: 'Participants', key: 'PERSON#pp_1',
    attributes: ['pk', 'sk', 'list_ids'], context: NONE },
  { what: 'a list\'s count', action: 'dynamodb:UpdateItem', table: 'Participants', key: `WS#${WS}#LIST#ls_1`,
    attributes: ['pk', 'sk', 'member_count'], context: NONE },
  // An erasure by email's asks' step (lambda/jobs/retention/participants.py `_asks_page`): a page of the asks' listing,
  // an erased sender's ask recorded, then its sender's address removed.
  { what: 'the asks\' listing\'s senders', action: 'dynamodb:Query', table: 'Participants', index: 'gsi1', key: 'ASKS',
    attributes: ['pk', 'sk', 'gsi1pk', 'gsi1sk', 'created_by_email'], context: SPECIFIC },
  { what: 'an ask\'s record', action: 'dynamodb:PutItem', table: 'Aggregates', key: 'AUDIT#tombstone#asks' },
  // (7.610.00, the Mac VoC's 22:14 on b-) An erasure by email's people index read (lambda/jobs/retention/participants.py
  // `_indexed`): the person's key alone projected, in a workspace and in the deployment.
  { what: 'a workspace\'s people index', action: 'dynamodb:Query', table: 'Participants', index: 'gsi1',
    key: `WS#${WS}#PEOPLE`, attributes: ['pk'], context: SPECIFIC },
  { what: 'the deployment\'s people index', action: 'dynamodb:Query', table: 'Participants', index: 'gsi1',
    key: 'PEOPLE', attributes: ['pk'], context: SPECIFIC },
  { what: 'an ask\'s sender\'s address removed', action: 'dynamodb:UpdateItem', table: 'Participants',
    key: 'ASK#ask_0123456789abcdef', attributes: ['pk', 'sk', 'created_by_email'], context: NONE },
  // The participant erasure's audit puts and deletes.
  { what: 'a participant\'s tombstone', action: 'dynamodb:PutItem', table: 'Participants',
    key: 'AUDIT#tombstone#participant', attributes: TOMBSTONE },
  { what: 'a participant\'s delete record', action: 'dynamodb:PutItem', table: 'Participants', key: 'AUDIT#delete',
    attributes: DELETE_RECORD },
  { what: 'a participant', action: 'dynamodb:DeleteItem', table: 'Participants', key: 'PERSON#pp_1' },
  { what: 'a participant\'s guard', action: 'dynamodb:DeleteItem', table: 'Participants', key: 'EMAIL#abc' },
  { what: 'a workspace participant', action: 'dynamodb:DeleteItem', table: 'Participants', key: `WS#${WS}#PERSON#pp_1` },
  { what: 'a participant\'s tokens (a batch)', action: 'dynamodb:BatchWriteItem', table: 'Participants', key: 'TOKEN#t1' },
  { what: 'a participant\'s project links (a batch)', action: 'dynamodb:BatchWriteItem', table: 'Participants',
    key: 'PROJECT#pr_1' },
  { what: 'a participant\'s own rows (a batch)', action: 'dynamodb:BatchWriteItem', table: 'Participants',
    key: 'PERSON#pp_1' },
  { what: 'a workspace participant\'s own rows (a batch)', action: 'dynamodb:BatchWriteItem', table: 'Participants',
    key: `WS#${WS}#PERSON#pp_1` },
  // 7.93.00 (3g-d2): the gap check's page of live projects (their keys) and its lookup of one in PROJECT_IDS.
  { what: 'the project index\'s keys', action: 'dynamodb:Query', table: 'Projects', index: 'gsi1-by-type',
    key: 'TYPE#PROJECT', attributes: ['pk', 'sk'], context: SPECIFIC },
  { what: 'a page\'s registry rows (a batch)', action: 'dynamodb:BatchGetItem', table: 'Projects', key: 'PROJECT_IDS',
    attributes: ['pk', 'sk'] },
  // 7.96.00: a workspace's erasure finds its items by index, keys only (lambda/jobs/retention/item_walk.py), reads
  // each hit again from the table (the inline GetItem) and its workspace's META's created_at (where the walk starts).
  { what: 'a workspace day\'s keys', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi1-by-date',
    key: `WS#${WS}#DATE#2026-11-27`, attributes: ['pk', 'sk', 'gsi1pk', 'gsi1sk'], context: SPECIFIC },
  { what: 'a workspace id\'s keys', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi4-by-feedback-id',
    key: `WS#${WS}#FEEDBACK#0123456789abcdef0123456789abcdef`, attributes: ['pk', 'sk', 'gsi4pk'], context: SPECIFIC },
  // Filtered on the index by the erasure's own filter (its names may count in dynamodb:Attributes), keys returned.
  ...['author', 'csv_row_id', 'metadata'].map((field): Request => ({
    what: `a workspace day's keys filtered by ${field}`, action: 'dynamodb:Query', table: 'Feedback',
    index: 'gsi1-by-date', key: `WS#${WS}#DATE#2026-11-27`,
    attributes: ['pk', 'sk', 'gsi1pk', 'gsi1sk', field, 'source_platform'], context: SPECIFIC })),
  { what: 'a workspace id\'s keys filtered by its source id and source', action: 'dynamodb:Query', table: 'Feedback',
    index: 'gsi4-by-feedback-id', key: `WS#${WS}#FEEDBACK#0123456789abcdef0123456789abcdef`,
    attributes: ['pk', 'sk', 'gsi4pk', 'source_id', 'source_platform'], context: SPECIFIC },
  { what: 'a hit read again from the table', action: 'dynamodb:GetItem', table: 'Feedback', key: `WS#${WS}#SOURCE#web` },
  { what: 'a workspace\'s created_at', action: 'dynamodb:GetItem', table: 'Workspaces', key: `WS#${WS}`,
    attributes: ['pk', 'sk', 'created_at'], context: SPECIFIC },
  // 7.98.00 (3g-pin): an erasure by email's walk of the prototype pins (lambda/jobs/retention/pins.py): a project's
  // prototypes by Query (keys only), the scope's pin forms and each form's pins by Query, a pin's replies rewritten,
  // and its change recorded before and after (the projects walk's own records).
  { what: 'a deployment project\'s prototypes', action: 'dynamodb:Query', table: 'Projects', key: 'PROJECT#p1',
    attributes: ['pk', 'sk'], context: SPECIFIC },
  { what: 'a workspace project\'s prototypes', action: 'dynamodb:Query', table: 'Projects', key: `WS#${WS}#PROJECT#p1`,
    attributes: ['pk', 'sk'], context: SPECIFIC },
  ...['FEEDBACK_FORM', `WS#${WS}#FEEDBACK_FORM`].map((key): Request => ({
    what: `the pin forms of ${key}`, action: 'dynamodb:Query', table: 'Aggregates', key, attributes: ['pk', 'sk'],
    context: SPECIFIC })),
  ...[`PINS#${PIN_FORM}`, `WS#${WS}#PINS#${PIN_FORM}`].flatMap((key): Request[] => [
    { what: `the pins of ${key}`, action: 'dynamodb:Query', table: 'Aggregates', key,
      attributes: ['pk', 'sk', 'replies'], context: SPECIFIC },
    { what: `a pin's replies in ${key}`, action: 'dynamodb:UpdateItem', table: 'Aggregates', key,
      attributes: ['pk', 'sk', 'replies'], context: NONE },
  ]),
  ...['AUDIT#tombstone#deployment_projects', 'AUDIT#tombstone#workspace_projects'].map((key): Request => ({
    what: `a pin's record in ${key}`, action: 'dynamodb:PutItem', table: 'Aggregates', key,
    attributes: [...TOMBSTONE, 'source', 'store', 'mode', 'run_id', 'job_id', 'kind', 'action'] })),
  // Raw objects, each with both delete actions.
  ...BRIEF_REQUESTS,
  ...PERSON_OWN_REQUESTS,
  ...REVIEW_COPIES_REQUESTS,
  ...['raw/web/2026/01/01/f1/0123456789abcdef.json', 'silver/web/f1/20260101T000000000000Z-0a.json',
    `ws/${WS}/raw/web/2026/01/01/f1/0a.json`, `ws/${WS}/silver/web/f1/20260101T000000000000Z-0a.json`,
    `ws/${WS}/exports/ex_1/workspace-export.zip`].flatMap((object) => ['s3:DeleteObject', 's3:DeleteObjectVersion']
    .map((action) => ({ what: `${action} of ${object}`, action, object }))),
];
/** And with -c engineeringAgents=true. */
const ENGINEERING: readonly Request[] = [
  { what: 'an agent memory tombstone', action: 'dynamodb:PutItem', table: 'Engineering',
    key: 'AUDIT#tombstone#agent_memory_person', attributes: TOMBSTONE },
  { what: 'an agent memory delete record', action: 'dynamodb:PutItem', table: 'Engineering', key: 'AUDIT#delete',
    attributes: DELETE_RECORD },
  { what: 'a re-keyed confirmation', action: 'dynamodb:PutItem', table: 'Engineering', key: 'WS#default#AMEM#REPO#c1',
    attributes: ['pk', 'sk', 'source', 'comment_url', 'at'] },
  { what: 'a person\'s memory row', action: 'dynamodb:DeleteItem', table: 'Engineering',
    key: 'WS#default#AMEM#PERSON#3f2a6c1e-0b7d-4c55-9a51-2d3e4f5a6b7c', attributes: [] },
  // (8.00.00 per workspace) a workspace's own memory: the same statements, any one workspace id's partitions.
  { what: 'a workspace person\'s memory row', action: 'dynamodb:DeleteItem', table: 'Engineering',
    key: 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AMEM#PERSON#3f2a6c1e-0b7d-4c55-9a51-2d3e4f5a6b7c', attributes: [] },
  { what: 'a workspace run\'s erased evidence', action: 'dynamodb:UpdateItem', table: 'Engineering',
    key: 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RUN#01JF1000000000000000000002', attributes: ['pk', 'sk', 'feedback',
      'erased_evidence'], context: NONE },
  // 7.84.00's engineering policy: the reads, the attribute-held updates and the directory read.
  { what: 'a person\'s memory partition', action: 'dynamodb:Query', table: 'Engineering',
    key: 'WS#default#AMEM#PERSON#3f2a6c1e-0b7d-4c55-9a51-2d3e4f5a6b7c' },
  { what: 'a memory row\'s author', action: 'dynamodb:UpdateItem', table: 'Engineering', key: 'WS#default#AMEM#REPO#c1',
    attributes: ['pk', 'sk', 'author'], context: NONE },
  { what: 'the issue claims', action: 'dynamodb:Query', table: 'Agents', key: 'ISSUE_RUN#default',
    attributes: ['pk', 'sk', 'feedback_id', 'engineering_run_id', 'erased_evidence'], context: SPECIFIC },
  { what: 'a claim\'s mark', action: 'dynamodb:UpdateItem', table: 'Agents', key: 'ISSUE_RUN#default',
    attributes: ['pk', 'sk', 'feedback_id', 'erased_evidence'], context: NONE },
  { what: 'a month\'s runs list', action: 'dynamodb:Query', table: 'Engineering', key: 'WS#default#RUNLIST#2026-11',
    attributes: ['pk', 'sk'], context: SPECIFIC },
  { what: 'a run\'s META', action: 'dynamodb:Query', table: 'Engineering', key: 'WS#default#RUN#01JD0000000000000000000001',
    attributes: ['pk', 'sk', 'feedback', 'erased_evidence'], context: SPECIFIC },
  { what: 'a run\'s mark', action: 'dynamodb:UpdateItem', table: 'Engineering',
    key: 'WS#default#RUN#01JD0000000000000000000001', attributes: ['pk', 'sk', 'feedback', 'erased_evidence'],
    context: NONE },
  { what: 'the account the address names', action: 'cognito-idp:AdminGetUser', fragment: 'UserPool' },
  // (8.00.00, stream R3D) The administrators' names and typed texts, through the role's copy of the hard cap's Deny.
  { what: 'the engineering settings\' rows', action: 'dynamodb:Query', table: 'Agents', key: 'SETTINGS#engineering',
    attributes: ['pk', 'sk', 'by', 'updated_by', 'stored_by', 'by:fixer'], context: SPECIFIC },
  { what: 'the hard cap\'s setter', action: 'dynamodb:UpdateItem', table: 'Agents', key: 'SETTINGS#engineering',
    attributes: ['pk', 'sk', 'updated_by'], context: NONE },
  { what: 'a role\'s model\'s setter in a workspace', action: 'dynamodb:UpdateItem', table: 'Agents',
    key: `WS#${WS}#SETTINGS#engineering`, attributes: ['pk', 'sk', 'by:fixer'], context: NONE },
  { what: 'a connection change\'s typed reason', action: 'dynamodb:UpdateItem', table: 'Agents',
    key: 'CONNECTIONS#default', attributes: ['pk', 'sk', 'note'], context: NONE },
  { what: 'an attestation\'s names and reason', action: 'dynamodb:UpdateItem', table: 'Agents',
    key: `CONNECTIONS#${WS}#CI#c1`, attributes: ['pk', 'sk', 'by', 'by_name', 'reason'], context: NONE },
];

/** (8.00.00, stream R3D) What the worker may not do to the hard cap's and the connections' rows on any build: anything
 *  but the update of the administrators' names and typed texts, in the scopes' own partitions. */
const ADMIN_ROWS_REFUSED: readonly Request[] = [
  { what: 'the hard cap turned off', action: 'dynamodb:UpdateItem', table: 'Agents', key: 'SETTINGS#engineering',
    attributes: ['pk', 'sk', 'hard_cap'], context: NONE },
  { what: 'a setter rewritten beside the hard cap', action: 'dynamodb:UpdateItem', table: 'Agents',
    key: 'SETTINGS#engineering', attributes: ['pk', 'sk', 'updated_by', 'hard_cap'], context: NONE },
  { what: 'a role\'s model changed', action: 'dynamodb:UpdateItem', table: 'Agents', key: 'SETTINGS#engineering',
    attributes: ['pk', 'sk', 'model:fixer'], context: NONE },
  { what: 'the Kiro key\'s listing lock', action: 'dynamodb:UpdateItem', table: 'Agents', key: 'SETTINGS#engineering',
    attributes: ['pk', 'sk', 'listing'], context: NONE },
  { what: 'a connection\'s repository', action: 'dynamodb:UpdateItem', table: 'Agents', key: 'CONNECTIONS#default',
    attributes: ['pk', 'sk', 'repository'], context: NONE },
  { what: 'an attestation\'s state', action: 'dynamodb:UpdateItem', table: 'Agents', key: 'CONNECTIONS#default#CI#c1',
    attributes: ['pk', 'sk', 'state'], context: NONE },
  { what: 'a setter asked back whole', action: 'dynamodb:UpdateItem', table: 'Agents', key: 'SETTINGS#engineering',
    attributes: ['pk', 'sk', 'updated_by'], context: { 'dynamodb:ReturnValues': 'ALL_OLD' } },
  { what: 'a name in the GitHub App setup states', action: 'dynamodb:UpdateItem', table: 'Agents',
    key: 'CONNECTIONS#default#SETUP', attributes: ['pk', 'sk', 'by'], context: NONE },
  ...['dynamodb:PutItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem'].flatMap((action): Request[] =>
    ['SETTINGS#engineering', 'CONNECTIONS#default', `CONNECTIONS#${WS}#CI#c1`].map((key) => ({
      what: `${action} of ${key}`, action, table: 'Agents', key, attributes: ['pk', 'sk', 'updated_by'] }))),
];

/** What the worker may not do to voc-projects on any build (7.93.00, 3g-d2): no Scan (the fallback is gone), and the
 *  project index read for its keys, in the deployment's partition, with `SPECIFIC_ATTRIBUTES`, and nothing more. */
const PROJECTS_REFUSED: readonly Request[] = [
  { what: 'a Scan of the projects', action: 'dynamodb:Scan', table: 'Projects', attributes: ['pk', 'sk'],
    context: SPECIFIC },
  { what: 'a Scan of the projects naming no attribute', action: 'dynamodb:Scan', table: 'Projects', attributes: [] },
  { what: 'a project\'s owner through the index', action: 'dynamodb:Query', table: 'Projects', index: 'gsi1-by-type',
    key: 'TYPE#PROJECT', attributes: ['pk', 'sk', 'owner_email'], context: SPECIFIC },
  { what: 'whole rows through the index', action: 'dynamodb:Query', table: 'Projects', index: 'gsi1-by-type',
    key: 'TYPE#PROJECT', attributes: [], context: { 'dynamodb:Select': 'ALL_ATTRIBUTES' } },
  { what: 'a workspace\'s projects through the index', action: 'dynamodb:Query', table: 'Projects',
    index: 'gsi1-by-type', key: `WS#${WS}#TYPE#PROJECT`, attributes: ['pk', 'sk'], context: SPECIFIC },
  { what: 'a project\'s documents through the index', action: 'dynamodb:Query', table: 'Projects',
    index: 'gsi1-by-type', key: 'PROJECT#p1#DOCUMENTS', attributes: ['pk', 'sk'], context: SPECIFIC },
  { what: 'a project\'s META in a batch', action: 'dynamodb:BatchGetItem', table: 'Projects', key: 'PROJECT#p1',
    attributes: ['pk', 'sk'] },
  { what: 'a registry row\'s other attributes in a batch', action: 'dynamodb:BatchGetItem', table: 'Projects',
    key: 'PROJECT_IDS', attributes: ['pk', 'sk', 'created_at'] },
  { what: 'whole registry rows in a batch', action: 'dynamodb:BatchGetItem', table: 'Projects', key: 'PROJECT_IDS',
    attributes: [], context: { 'dynamodb:Select': 'ALL_ATTRIBUTES' } },
  // 7.100.00 (3h-S0): the switch row (`PROJECTS_SWITCH`) is written only by the operator's check, with the operator's
  // own credentials (scripts/projects/switch_projects.py), and the backfill marker (`DOCSHARE_IDS`) only by the
  // backfill: the worker writes neither, whatever attributes the request names.
  ...['dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem'].flatMap(
    (action): Request[] => ['PROJECTS_SWITCH', 'DOCSHARE_IDS'].map((key) => ({
      what: `${action} of ${key}`, action, table: 'Projects', key,
      attributes: ['pk', 'sk', 'switched_at', 'release', 'projects_checked', 'steps', 'marker_at', 'check',
        'applied_by'] }))),
];

/** What the worker may not do to the pins on any build (7.98.00, 3g-pin): find them by a Scan, or delete one (an erasure
 *  de-identifies a reply, never removes the pin). */
const PINS_REFUSED: readonly Request[] = [
  { what: 'a Scan of voc-aggregates for the pins', action: 'dynamodb:Scan', table: 'Aggregates' },
  { what: 'a pin\'s delete', action: 'dynamodb:DeleteItem', table: 'Aggregates', key: `PINS#${PIN_FORM}` },
  { what: 'a workspace pin\'s delete', action: 'dynamodb:DeleteItem', table: 'Aggregates',
    key: `WS#${WS}#PINS#${PIN_FORM}` },
  { what: 'a pin form\'s delete', action: 'dynamodb:DeleteItem', table: 'Aggregates', key: 'FEEDBACK_FORM' },
];

/** What the asks' step may not read or write: an ask's content (its subject, its message) beside its sender's
 *  address, a whole page of asks (no `Select`), another partition of the index with the address (the lists'), the
 *  address on any row but an ask's, or anything of an ask beside it. */
const ASKS_LISTING_REFUSED: readonly Request[] = [
  { what: 'the asks\' subjects', action: 'dynamodb:Query', table: 'Participants', index: 'gsi1', key: 'ASKS',
    attributes: ['pk', 'sk', 'gsi1pk', 'created_by_email', 'subject', 'message'], context: SPECIFIC },
  { what: 'the asks\' whole rows', action: 'dynamodb:Query', table: 'Participants', index: 'gsi1', key: 'ASKS',
    attributes: ['pk', 'sk', 'gsi1pk', 'created_by_email'] },
  { what: 'the lists\' listing', action: 'dynamodb:Query', table: 'Participants', index: 'gsi1', key: 'LISTS',
    attributes: ['pk', 'sk', 'gsi1pk', 'created_by_email'], context: SPECIFIC },
  { what: 'a sender\'s address on a person', action: 'dynamodb:UpdateItem', table: 'Participants', key: 'PERSON#pp_1',
    attributes: ['pk', 'sk', 'created_by_email'], context: NONE },
  { what: 'an ask\'s subject beside its sender\'s address', action: 'dynamodb:UpdateItem', table: 'Participants',
    key: 'ASK#ask_0123456789abcdef', attributes: ['pk', 'sk', 'created_by_email', 'subject'], context: NONE },
];
/** What the worker may not read of voc-feedback's indexes or a workspace's META on any build (7.96.00): a workspace's
 *  day and id partitions only, for their keys only, `SPECIFIC_ATTRIBUTES` required; never the deployment's
 *  partitions, another index, an attribute beyond the keys or whole rows. */
const FEEDBACK_INDEXES_REFUSED: readonly Request[] = [
  { what: 'the deployment\'s day', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi1-by-date',
    key: 'DATE#2026-11-27', attributes: ['pk', 'sk', 'gsi1pk', 'gsi1sk'], context: SPECIFIC },
  { what: 'the deployment\'s id', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi4-by-feedback-id',
    key: 'FEEDBACK#0123456789abcdef0123456789abcdef', attributes: ['pk', 'sk', 'gsi4pk'], context: SPECIFIC },
  { what: 'a workspace\'s category index', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi2-by-category',
    key: `WS#${WS}#CATEGORY#billing`, attributes: ['pk', 'sk', 'gsi2pk', 'gsi2sk'], context: SPECIFIC },
  { what: 'a workspace\'s channel index', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi5-by-channel',
    key: `WS#${WS}#CHANNEL#reviews`, attributes: ['pk', 'sk', 'gsi5pk', 'gsi1sk'], context: SPECIFIC },
  { what: 'a day\'s review texts', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi1-by-date',
    key: `WS#${WS}#DATE#2026-11-27`, attributes: ['pk', 'sk', 'gsi1pk', 'gsi1sk', 'original_text'], context: SPECIFIC },
  { what: 'an id\'s review texts beside its filter', action: 'dynamodb:Query', table: 'Feedback',
    index: 'gsi4-by-feedback-id', key: `WS#${WS}#FEEDBACK#0123456789abcdef0123456789abcdef`,
    attributes: ['pk', 'sk', 'gsi4pk', 'source_id', 'source_platform', 'original_text'], context: SPECIFIC },
  { what: 'a filtered day\'s whole rows', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi1-by-date',
    key: `WS#${WS}#DATE#2026-11-27`, attributes: ['pk', 'sk', 'gsi1pk', 'gsi1sk', 'author', 'source_platform'],
    context: { 'dynamodb:Select': 'ALL_ATTRIBUTES' } },
  { what: 'the deployment\'s day, filtered', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi1-by-date',
    key: 'DATE#2026-11-27', attributes: ['pk', 'sk', 'gsi1pk', 'gsi1sk', 'author'], context: SPECIFIC },
  { what: 'a workspace\'s category index, filtered', action: 'dynamodb:Query', table: 'Feedback',
    index: 'gsi2-by-category', key: `WS#${WS}#CATEGORY#billing`, attributes: ['pk', 'sk', 'gsi2pk', 'gsi2sk', 'author'],
    context: SPECIFIC },
  { what: 'a day\'s whole rows', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi1-by-date',
    key: `WS#${WS}#DATE#2026-11-27`, attributes: [], context: { 'dynamodb:Select': 'ALL_ATTRIBUTES' } },
  { what: 'a day\'s keys without a projection', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi1-by-date',
    key: `WS#${WS}#DATE#2026-11-27`, attributes: ['pk', 'sk', 'gsi1pk', 'gsi1sk'],
    context: { 'dynamodb:Select': 'ALL_ATTRIBUTES' } },
  { what: 'an id\'s whole rows', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi4-by-feedback-id',
    key: `WS#${WS}#FEEDBACK#0123456789abcdef0123456789abcdef`, attributes: [],
    context: { 'dynamodb:Select': 'ALL_ATTRIBUTES' } },
  // A whole-item projection by the index's own word (both indexes project ALL), filtered or not.
  { what: 'a day\'s projected rows', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi1-by-date',
    key: `WS#${WS}#DATE#2026-11-27`, attributes: [], context: { 'dynamodb:Select': 'ALL_PROJECTED_ATTRIBUTES' } },
  { what: 'a filtered day\'s projected rows', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi1-by-date',
    key: `WS#${WS}#DATE#2026-11-27`, attributes: ['pk', 'sk', 'gsi1pk', 'gsi1sk', 'author', 'source_platform'],
    context: { 'dynamodb:Select': 'ALL_PROJECTED_ATTRIBUTES' } },
  { what: 'an id\'s projected rows', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi4-by-feedback-id',
    key: `WS#${WS}#FEEDBACK#0123456789abcdef0123456789abcdef`, attributes: [],
    context: { 'dynamodb:Select': 'ALL_PROJECTED_ATTRIBUTES' } },
  { what: 'a filtered id\'s projected rows', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi4-by-feedback-id',
    key: `WS#${WS}#FEEDBACK#0123456789abcdef0123456789abcdef`,
    attributes: ['pk', 'sk', 'gsi4pk', 'source_id', 'source_platform'],
    context: { 'dynamodb:Select': 'ALL_PROJECTED_ATTRIBUTES' } },
  { what: 'an id\'s day keys', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi4-by-feedback-id',
    key: `WS#${WS}#FEEDBACK#0123456789abcdef0123456789abcdef`, attributes: ['pk', 'sk', 'gsi4pk', 'gsi1pk'],
    context: SPECIFIC },
  { what: 'a day partition on the id index', action: 'dynamodb:Query', table: 'Feedback', index: 'gsi4-by-feedback-id',
    key: `WS#${WS}#DATE#2026-11-27`, attributes: ['pk', 'sk', 'gsi4pk'], context: SPECIFIC },
  { what: 'a workspace\'s name', action: 'dynamodb:GetItem', table: 'Workspaces', key: `WS#${WS}`,
    attributes: ['pk', 'sk', 'name'], context: SPECIFIC },
  { what: 'a workspace\'s whole META', action: 'dynamodb:GetItem', table: 'Workspaces', key: `WS#${WS}`,
    attributes: [], context: { 'dynamodb:Select': 'ALL_ATTRIBUTES' } },
];

/** The guarded tables voc-retention writes audit rows in on each build, and those where it is held to its own audit
 *  partitions (voc-aggregates: any `AUDIT#*` row is its own to put, retention rows and tombstones; never to change). */
const CHANGES = ['dynamodb:DeleteItem', 'dynamodb:UpdateItem', 'dynamodb:BatchWriteItem'];
const changesOf = (tables: readonly string[]) => tables.flatMap((table) => CHANGES.map((action) => [table, action]));

/** What the worker may not do in voc-workspaces' audit (8.00.00): put a row outside one workspace's own audit
 *  partition (the platform's delete rows, a key past the workspace id), read a workspace's audit back, or change one. */
const WORKSPACE_AUDIT_REFUSED: readonly Request[] = [
  { what: 'a put in the platform\'s delete audit', action: 'dynamodb:PutItem', table: 'Workspaces',
    key: 'AUDIT#workspace-deletes' },
  { what: 'a put past a workspace id', action: 'dynamodb:PutItem', table: 'Workspaces', key: `AUDIT#WS#${WS}#x` },
  { what: 'a read of a workspace\'s audit', action: 'dynamodb:GetItem', table: 'Workspaces', key: `AUDIT#WS#${WS}`,
    attributes: ['pk', 'sk', 'files_needing_review'], context: SPECIFIC },
  ...CHANGES.filter((action) => action !== 'dynamodb:UpdateItem').map((action): Request => ({
    what: `${action} of a workspace's audit row`, action, table: 'Workspaces', key: `AUDIT#WS#${WS}`, attributes: [] })),
  // (8.00.00, G104) an update only to replace a +1 record's id (lambda/jobs/retention/support_audit_ids.py): of any
  // other attribute, or of a review list's, it is refused
  { what: 'an update of a workspace audit row\'s other attribute', action: 'dynamodb:UpdateItem', table: 'Workspaces',
    key: `AUDIT#WS#${WS}`, attributes: ['pk', 'sk', 'files_needing_review'], context: NONE },
  { what: 'an id replacement that also rewrites the actor', action: 'dynamodb:UpdateItem', table: 'Workspaces',
    key: `AUDIT#WS#${WS}`, attributes: ['pk', 'sk', 'target', 'id_replaced_by', 'actor'], context: NONE },
  { what: 'an id replacement in another audit partition of the boards', action: 'dynamodb:UpdateItem',
    table: 'FeatureRequests', key: 'AUDIT#tombstone#x', attributes: ['pk', 'sk', 'target', 'id_replaced_by'],
    context: NONE },
  { what: 'a +1 record\'s actor rewritten', action: 'dynamodb:UpdateItem', table: 'FeatureRequests', key: 'AUDIT#delete',
    attributes: ['pk', 'sk', 'actor'], context: NONE },
];

describe.each([
  ['the default build', {}, EVERY_BUILD, ['Participants', 'Aggregates', 'Workspaces'], ['Participants', 'Workspaces']],
  ['the engineering build', { engineeringAgents: true }, [...EVERY_BUILD, ...ENGINEERING],
    ['Participants', 'Aggregates', 'Engineering', 'Workspaces'], ['Participants', 'Engineering', 'Workspaces']],
] as const)('voc-retention\'s effective permissions, %s', (_build, context, requests, guarded, heldToOwn) => {
  const statements = retentionStatements(synthProcessingTemplate({ withIndexes: true, context }));

  it.each(requests.map((request) => [request.what, request]))('allows %s and no Deny cancels it', (_what, request) => {
    const answer = evaluate(statements, request);
    expect(answer.deniedBy).toStrictEqual([]);
    expect(answer.allowedBy).toBeGreaterThan(0);
  });

  it.each([...PROJECTS_REFUSED, ...FEEDBACK_INDEXES_REFUSED, ...PINS_REFUSED, ...ASKS_LISTING_REFUSED, ...BRIEFS_REFUSED,
    ...PERSON_OWN_REFUSED, ...REVIEW_COPIES_REFUSED, ...WORKSPACE_AUDIT_REFUSED, ...ADMIN_ROWS_REFUSED]
    .map((request) => [request.what, request]))('refuses %s', (_what, request) => {
    expect(allowed(evaluate(statements, request))).toBe(false);
  });

  it.each(changesOf(guarded))('%s: the guard still refuses %s of an audit row', (table, action) => {
    expect(allowed(evaluate(statements, { what: 'a change', action, table, key: 'AUDIT#delete', attributes: [] })))
      .toBe(false);
  });

  it.each(heldToOwn)('%s: the guard still refuses a forged audit put', (table) => {
    expect(allowed(evaluate(statements, { what: 'a forged row', action: 'dynamodb:PutItem', table, key: 'AUDIT#WS#x',
      attributes: ['pk', 'sk'] }))).toBe(false);
  });
});

describe('the evaluator', () => {
  // A table VocCoreStack holds (keys pk, sk), so an attribute limit counts its keys as DynamoDB does (7.610.00).
  const request: Request = { what: 'a put', action: 'dynamodb:PutItem', table: 'Aggregates', key: 'AUDIT#delete' };
  const table = { 'Fn::GetAtt': ['AggregatesAB12CD34', 'Arn'] };
  const index = { 'Fn::Join': ['', [table, '/index/*']] };
  const limited: Statement = { Effect: 'Allow', Action: 'dynamodb:PutItem', Resource: table,
    Condition: { 'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk'] } } };
  const sendsSelect: Request = { ...request, context: SPECIFIC };

  it.each([
    // A key the request does not send: negated operators, Null true, IfExists and ForAllValues hold.
    ['a negated operator on a missing key', 'StringNotEquals', 'aws:SourceVpc', ['vpc-1'], request, true],
    ['ArnNot on a missing key', 'ArnNotLike', 'aws:SourceArn', ['arn:*'], request, true],
    ['ForAnyValue on a missing key', 'ForAnyValue:StringNotLike', 'dynamodb:Attributes', ['x'], request, false],
    ['Null true on a missing key', 'Null', 'aws:SourceVpc', ['true'], request, true],
    ['Null false on a missing key', 'Null', 'aws:SourceVpc', ['false'], request, false],
    ['IfExists on a missing key', 'StringEqualsIfExists', 'dynamodb:ReturnValues', ['NONE'], request, true],
    ['ForAllValues on a missing key', 'ForAllValues:StringEquals', 'dynamodb:Attributes', ['pk'], request, true],
    ['a positive operator on a missing key', 'StringEquals', 'dynamodb:Select', ['SPECIFIC_ATTRIBUTES'], request, false],
    // Keys the request sends.
    ['StringLike on a sent key', 'ForAnyValue:StringLike', 'dynamodb:LeadingKeys', ['AUDIT#*'], request, true],
    ['StringNotEquals on a sent key', 'ForAnyValue:StringNotEquals', 'dynamodb:LeadingKeys', ['AUDIT#delete'], request,
      false],
    ['a context key it sends', 'StringEquals', 'dynamodb:Select', ['SPECIFIC_ATTRIBUTES'], sendsSelect, true],
  ] as const)('holds %s as IAM does', (_what, operator, conditionKey, values, asked, expected) => {
    expect(holds(operator, conditionKey, values, asked)).toBe(expected);
  });

  it('throws on an operator it does not model', () => {
    expect(() => holds('NumericLessThan', 'dynamodb:LeadingKeys', ['1'], request)).toThrow(/operator/);
  });

  it('throws on attributes asked of a table this build does not hold, never counting their keys as none', () => {
    // A renamed table would else let a request count the attributes it names alone, and an old grant pass again.
    const gone: Request = { ...request, table: 'Gone', attributes: ['pk'] };
    expect(() => holds('ForAllValues:StringEquals', 'dynamodb:Attributes', ['pk'], gone)).toThrow(/no table Gone/);
  });

  it('throws on attributes asked of an index the table does not have', () => {
    const noIndex: Request = { ...request, action: 'dynamodb:Query', index: 'gone', attributes: ['pk'] };
    expect(() => holds('ForAllValues:StringEquals', 'dynamodb:Attributes', ['pk'], noIndex))
      .toThrow(/no index gone on Aggregates/);
  });

  it.each([
    ['a Deny on a key the request does not send', { Effect: 'Deny', Action: 'dynamodb:PutItem', Resource: table,
      Condition: { StringNotEquals: { 'aws:SourceVpc': 'vpc-1' } } }, request, true],
    ['a resource of *', { Effect: 'Allow', Action: 'dynamodb:PutItem', Resource: '*' }, request, true],
    ['an action glob *Item', { Effect: 'Allow', Action: 'dynamodb:*Item', Resource: '*' }, request, true],
    ['an action glob Delete* to a put', { Effect: 'Allow', Action: 'dynamodb:Delete*', Resource: '*' }, request, false],
    ['an action glob Delete* to a delete', { Effect: 'Allow', Action: 'dynamodb:Delete*', Resource: '*' },
      { ...request, action: 'dynamodb:DeleteItem' }, true],
    ['an index ARN alone', { Effect: 'Allow', Action: 'dynamodb:PutItem', Resource: [index] }, request, false],
    ['the table beside its index', { Effect: 'Allow', Action: 'dynamodb:PutItem', Resource: [table, index] }, request,
      true],
    ['an attribute limit the request keeps', limited, { ...request, attributes: ['pk', 'sk'] }, true],
    ['an attribute limit the request passes', limited, { ...request, attributes: ['pk', 'sk', 'other'] }, false],
  ] as const)('applies %s as IAM does', (_what, statement, asked, expected) => {
    expect(applies(statement, asked)).toBe(expected);
  });

  it.each([
    ['NotResource', { Effect: 'Allow', Action: 'dynamodb:PutItem', NotResource: 'x' }, /Not/],
    ['NotAction', { Effect: 'Allow', NotAction: 'dynamodb:GetItem', Resource: '*' }, /Not/],
    ['an attribute limit on a request that lists none', limited, /limits the attributes/],
  ] as const)('refuses %s', (_what, statement, message) => {
    expect(() => applies(statement, request)).toThrow(message);
  });
});
