/**
 * The oracle of the `-c engineeringWorkspace=<id>` specs (lib/app-engineering-workspace.test.ts, the whole app;
 * lib/utils/engineering-workspace.test.ts, the processing stack): written out here rather than imported from the code
 * they check (their rule), so a build that lost the scope fails at their assertions. The policy documents' shapes,
 * CDK's own handlers, a flagged template mapped back to `default`, and each role's inline policy size as IAM counts it.
 */
import { z } from 'zod';

import { resolvedPolicySize } from './policy-size';

/** lambda/shared/engineering_scope.py `ENGINEERING_WORKSPACE_ENV`: the variable every Lambda gets with the flag. */
export const ENGINEERING_WORKSPACE_VARIABLE = 'ENGINEERING_WORKSPACE';

export const StatementSchema = z.looseObject({ Effect: z.string(), Sid: z.string().optional() });
export const DocumentSchema = z.looseObject({ Statement: z.array(StatementSchema) });
/** CDK's own handlers, raw `CfnResource`s of the function type an aspect does not visit, which run none of this repo's
 *  code (app-workspaces-native.test.ts names the same). */
export const CDK_HANDLERS =
  /^(CustomS3AutoDeleteObjectsCustomResourceProviderHandler|BucketNotificationsHandler|CustomCrossRegionExport)/;

const isEmptyRecord = (value: unknown): boolean =>
  typeof value === 'object' && value !== null && !Array.isArray(value) && Object.keys(value).length === 0;

/**
 * `value` with `workspaceId` spelled `default` again, `ENGINEERING_WORKSPACE` dropped and each array's repeats removed
 * (a Deny's two scopes become one), so a flagged template compares with the unflagged one. With
 * `dropEmptyEnvironment`, a function whose one variable was the flag's (no environment in the unflagged synth) loses
 * the `Environment` left with no `Variables` too.
 */
export function mappedBack(value: unknown, workspaceId: string, options: { dropEmptyEnvironment?: boolean } = {}): unknown {
  const back = (entry: unknown): unknown => mappedBack(entry, workspaceId, options);
  if (typeof value === 'string') return value.replaceAll(workspaceId, 'default');
  if (Array.isArray(value)) {
    const seen = new Set<string>();
    return value.map(back).filter((entry) => {
      const key = JSON.stringify(entry);
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }
  if (typeof value === 'object' && value !== null) {
    return Object.fromEntries(Object.entries(value).filter(([key]) => key !== ENGINEERING_WORKSPACE_VARIABLE)
      .map(([key, entry]): [string, unknown] => [key, back(entry)])
      .filter(([key, entry]) => !(options.dropEmptyEnvironment === true
        && (key === 'Variables' || key === 'Environment') && isEmptyRecord(entry))));
  }
  return value;
}

/** Any one workspace id's exact shape in a grant (core-buckets.ts `WORKSPACE_ID_PATTERN`), written out. */
export const ANY_WORKSPACE_ID = `ws_${'?'.repeat(26)}`;
/** The engineering keys' `default` spellings and their any-one-id twins (8.00.00: without the flag a grant names both). */
const DEFAULT_SPELLINGS: readonly (readonly [string, string])[] = [
  ['WS#default#', `WS#${ANY_WORKSPACE_ID}#`], ['ws/default/', `ws/${ANY_WORKSPACE_ID}/`]];
const twinOf = (json: string): string =>
  DEFAULT_SPELLINGS.reduce((text, [from, to]) => text.replaceAll(from, to), json);

/**
 * `value` with every array entry that names an engineering key under `default` dropped where the same array holds its
 * twin under any one workspace id (8.00.00: an unflagged grant names `default` and the any-id pattern, a flagged one
 * the pattern alone, core-buckets.ts `engineeringGrantScopesOf`), so the two templates compare once the flagged one is
 * mapped back (`mappedBack`). An entry whose twin is not beside it stays: a lone `default` key is a difference.
 */
export function withoutDefaultTwins(value: unknown): unknown {
  if (Array.isArray(value)) {
    const entries = value.map(withoutDefaultTwins);
    const texts = new Set(entries.map((entry) => JSON.stringify(entry)));
    return entries.filter((entry) => {
      const text = JSON.stringify(entry);
      const twin = twinOf(text);
      return twin === text || !texts.has(twin);
    });
  }
  if (typeof value === 'object' && value !== null) {
    return Object.fromEntries(Object.entries(value).map(([key, entry]) => {
      const kept = withoutDefaultTwins(entry);
      // CDK writes a statement's one resource as itself, not a list of one: as the flagged template does.
      const lone = key === 'Resource' && Array.isArray(entry) && entry.length > 1 && Array.isArray(kept)
        && kept.length === 1;
      return [key, lone ? kept[0] : kept];
    }));
  }
  return value;
}

export interface SizedResource {
  readonly stack?: string;
  readonly logicalId: string;
  readonly Type: string;
  readonly Properties?: Record<string, unknown>;
}

/** Each role's inline policies' size together (resolvedPolicySize): its own `Policies` and every AWS::IAM::Policy
 *  attached to it, keyed by the role's reference (and its stack). */
export function inlinePolicySizesByRole(resources: Iterable<SizedResource>): Map<string, number> {
  const byRole = new Map<string, number>();
  const add = (role: string, size: number) => byRole.set(role, (byRole.get(role) ?? 0) + size);
  for (const { stack, logicalId, Type, Properties } of resources) {
    const keyOf = (role: unknown) => (stack === undefined ? '' : `${stack}/`) + JSON.stringify(role);
    if (Type === 'AWS::IAM::Role') {
      for (const policy of z.array(z.looseObject({ PolicyDocument: z.unknown() })).parse(Properties?.Policies ?? [])) {
        add(keyOf({ Ref: logicalId }), resolvedPolicySize(policy.PolicyDocument));
      }
    }
    if (Type !== 'AWS::IAM::Policy') continue;
    for (const role of z.array(z.unknown()).parse(Properties?.Roles ?? [])) {
      add(keyOf(role), resolvedPolicySize(Properties?.PolicyDocument));
    }
  }
  return byRole;
}
