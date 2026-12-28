/**
 * `-c workshop=true`: the synth is an AWS Workshop Studio event's (`npm run generate:workshop-artifacts`,
 * docs/deployment.md "Workshop Studio artifacts"). A Workshop event is ALWAYS a fresh deployment into an empty
 * account, deleted with the event: no upgrade from an earlier release, no migration, no data from before. So the
 * resources that exist only to carry an earlier deployment across an upgrade are left out of its templates (every
 * one is listed in docs/deployment.md, each beside the reason a fresh deployment never needs it); everything a fresh
 * deployment does use stays.
 *
 * Off by default; without the flag every template is as it always was. The flag needs `-c protectData=false`
 * (a workshop leaves nothing behind, lib/utils/data-protection.ts): a resource left out may be one whose delete only
 * cleans a table that a protected stack would keep.
 */
import * as cdk from 'aws-cdk-lib';
import type { IConstruct } from 'constructs';

import { booleanContextFlag } from './context-flag';
import { dataProtectionOf } from './data-protection';

export const WORKSHOP_CONTEXT = 'workshop';

/** Whether this synth builds a fresh Workshop Studio deployment (`-c workshop=true|false`, off by default). */
export function isFreshWorkshop(scope: IConstruct): boolean {
  const on = booleanContextFlag(scope.node.tryGetContext(WORKSHOP_CONTEXT), WORKSHOP_CONTEXT, false,
    'Use -c workshop=true|false.');
  if (on && dataProtectionOf(scope).removalPolicy !== cdk.RemovalPolicy.DESTROY) {
    throw new Error('-c workshop=true builds a disposable Workshop Studio deployment: synthesize it with -c protectData=false.');
  }
  return on;
}
