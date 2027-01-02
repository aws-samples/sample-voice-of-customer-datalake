/**
 * The voc-engineering partitions an engineering grant names (8.00.00, the PR #606 review, cdk-01 and its follow-up):
 * `WS#<scope>#<tail>` under each scope the grant names (lib/stacks/core-buckets.ts `engineeringGrantScopesOf`:
 * `default`, the deployment's own, unless -c engineeringWorkspace names its id, and any one workspace id, the 26
 * characters of one id), never `WS#*#<tail>`, whose `*` also matches `#` and so would reach a partition of any family
 * that holds `#<tail>` inside it (`WS#*#REPO#*` reached the agent memory's `WS#<ws>#AMEM#REPO#…`, `WS#*#RUN#*` any key
 * with `#RUN#` in it).
 *
 * An Allow names these. A Deny may stay wider: it can only refuse more (lib/stacks/engineering-bus.ts).
 */
import type { IConstruct } from 'constructs';

import { engineeringKeysOf } from '../stacks/core-buckets';

/** `WS#<scope>#<tail>` under each scope an engineering grant names, in that order (`default` first when named). */
export function engineeringPartitionsOf(scope: IConstruct, tail: string): string[] {
  return engineeringKeysOf(scope, (keys) => `WS#${keys.workspace}#${tail}`);
}

/** A family's partitions, `WS#<scope>#<family>#*` under each scope an engineering grant names. */
export function engineeringFamilyPartitions(scope: IConstruct, family: string): string[] {
  return engineeringPartitionsOf(scope, `${family}#*`);
}
