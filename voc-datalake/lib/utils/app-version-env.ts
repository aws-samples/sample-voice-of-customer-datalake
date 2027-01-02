/**
 * `APP_VERSION` on every Lambda that reads voc-aggregates (7.133.00, projects 3h-M0c).
 *
 * The retention windows' upgrade step (scripts/retention/move_windows.py) strips the windows from the deployment's
 * source profiles only once every function naming voc-aggregates in its `AGGREGATES_TABLE` reports a release that
 * reads them from the platform row (`APP_VERSION` 7.133.0 or later): an older function would then read no window. Until
 * this aspect only a few functions carried `APP_VERSION` (the retention worker, the ingestors and the webhooks did
 * not), so the step could never tell. Every function that names the table gets it here, from the one source the SPA's
 * System page and the connectors read (connector-version.ts `appVersion`); a function that already sets it keeps the
 * same value. A function without `AGGREGATES_TABLE` is left as it is, so the templates of the functions that do not
 * read the table do not move.
 */
import * as cdk from 'aws-cdk-lib';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import type { IConstruct } from 'constructs';
import { appVersion } from './connector-version';

const APP_VERSION_ENV = 'APP_VERSION';
const AGGREGATES_TABLE_ENV = 'AGGREGATES_TABLE';

/** The names of the variables a function was built with: ``lambda.Function`` keeps them in a private map (``keys()``)
 *  until synth, and offers no public reader. Throws at synth when that member is not there as read (an aws-cdk-lib
 *  that changed it): an empty answer would set ``APP_VERSION`` nowhere, and the upgrade step would wait for good. */
function variableNames(fn: lambda.Function): readonly string[] {
  const env: unknown = Reflect.get(fn, 'environment');
  const keys: unknown = typeof env === 'object' && env !== null ? Reflect.get(env, 'keys') : undefined;
  const names: unknown = typeof keys === 'function' ? Reflect.apply(keys, env, []) : undefined;
  if (!isIterable(names)) {
    throw new Error(`app-version-env: cannot read the environment of ${fn.node.path} (aws-cdk-lib's lambda.Function `
      + 'no longer keeps a private `environment` map): APP_VERSION would be set on no function');
  }
  return Array.from(names).filter((name): name is string => typeof name === 'string');
}

function isIterable(value: unknown): value is Iterable<unknown> {
  return typeof value === 'object' && value !== null && Symbol.iterator in value;
}

class AppVersionEnvAspect implements cdk.IAspect {
  constructor(private readonly version: string) {}

  visit(node: IConstruct): void {
    if (node instanceof lambda.Function && variableNames(node).includes(AGGREGATES_TABLE_ENV)) {
      node.addEnvironment(APP_VERSION_ENV, this.version);
    }
  }
}

/** Set `APP_VERSION` on every function under `scope` that names voc-aggregates (see the module comment). */
export function applyAppVersionEnv(scope: IConstruct): void {
  cdk.Aspects.of(scope).add(new AppVersionEnvAspect(appVersion()));
}
