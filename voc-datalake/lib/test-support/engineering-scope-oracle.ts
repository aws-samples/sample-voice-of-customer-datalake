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

/** A template resource as the size check reads it; `stack` keys a whole app's roles apart. */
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
