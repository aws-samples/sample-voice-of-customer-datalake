/**
 * (8.00.00) One role's Denies, gathered in one customer-managed policy attached to that role alone
 * (lib/utils/audit-row-guard.ts `guardDeniesIn`: the retention worker, whose policies are at IAM's quotas).
 *
 * The guards (audit-row-guard.ts, one-writer-rows.ts, history-row-guard.ts) add their Denies to every holder that writes
 * a guarded table: the role's own policy and each customer-managed policy. A policy attached to that one role alone
 * needs no Denies of its own: a Deny binds wherever the role's policies are attached, so the role's Denies policy holds
 * them for it. Gathered, the holders repeat one another (each writes voc-workspaces, say), so a Deny that differs from
 * one already there only by its resources joins it: `Deny X on A` and `Deny X on B` is `Deny X on A, B` (the same
 * actions, the same conditions: in IAM's evaluation the same refusals). A Deny that differs in anything else is kept as
 * it is, beside the other, so the role is refused exactly what each holder's Denies refused; its Sid is numbered when
 * another holder's statement took it (Sids are unique in a policy).
 */
import type * as iam from 'aws-cdk-lib/aws-iam';
import { z } from 'zod';

import { byCodeUnit } from './compare';

/** The Denies each policy got through {@link addRoleDeny}, to find the one a new Deny repeats. */
const ADDED = new WeakMap<iam.ManagedPolicy, iam.PolicyStatement[]>();

const StatementJsonSchema = z.record(z.string(), z.unknown());

/** The statement keys that make its resources impossible to join (a resource policy's, or a NotResource). */
const UNJOINABLE_KEYS = ['NotResource', 'Principal', 'NotPrincipal'];

/** A JSON value with its keys ordered and every string array sorted: a condition's values are a set. */
function normalized(value: unknown): unknown {
  if (Array.isArray(value)) {
    const items: unknown[] = value.map(normalized);
    const strings = items.filter((item): item is string => typeof item === 'string');
    return strings.length === items.length ? [...strings].sort(byCodeUnit) : items;
  }
  if (value !== null && typeof value === 'object') {
    return Object.fromEntries(Object.entries(value).sort(([a], [b]) => byCodeUnit(a, b))
      .map(([key, inner]) => [key, normalized(inner)]));
  }
  return value;
}

/** What a Deny refuses but for its resources and Sid; undefined for a statement whose resources may not be joined. */
function shapeOf(statement: iam.PolicyStatement): string | undefined {
  const json = StatementJsonSchema.parse(statement.toStatementJson());
  if (UNJOINABLE_KEYS.some((key) => key in json) || !('Resource' in json)) return undefined;
  const rest = Object.entries(json).filter(([key]) => key !== 'Sid' && key !== 'Resource');
  return JSON.stringify(normalized(Object.fromEntries(rest)));
}

/** `sid`, or the first `sid<n>` (n = 2, 3, …) no statement of `taken` holds. */
function freeSid(sid: string | undefined, taken: readonly iam.PolicyStatement[]): string | undefined {
  if (sid === undefined) return undefined;
  const used = new Set(taken.map((statement) => statement.sid));
  if (!used.has(sid)) return sid;
  let n = 2;
  while (used.has(`${sid}${n}`)) n += 1;
  return `${sid}${n}`;
}

/** Add the Deny `statement` to `policy`, joined to one that differs from it by its resources alone (module comment). */
export function addRoleDeny(policy: iam.ManagedPolicy, statement: iam.PolicyStatement): void {
  const added = ADDED.get(policy) ?? [];
  const shape = shapeOf(statement);
  const same = shape === undefined ? undefined : added.find((existing) => shapeOf(existing) === shape);
  if (same !== undefined) {
    const known = new Set(same.resources);
    same.addResources(...statement.resources.filter((resource) => !known.has(resource)));
    return;
  }
  const sid = freeSid(statement.sid, added);
  const kept = sid === statement.sid ? statement : statement.copy({ sid });
  policy.addStatements(kept);
  ADDED.set(policy, [...added, kept]);
}
