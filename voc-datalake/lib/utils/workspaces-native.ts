/**
 * The projects' switch (3h-S12a-1; docs/multi-workspace.md, "3h, the switch"): `-c workspacesNative=true` turns the
 * projects seam on for a deployment born on workspaces, or for b- while the rest of S12a is built.
 *
 *   -c workspacesNative=false  (default) the seam off: the projects API ignores `X-Workspace-Id`, as it always has.
 *   -c workspacesNative=true   `PROJECTS_RESOLVE=true` on every Lambda: lambda/shared/project_request_scope.py
 *                              `RESOLVE` reads it once at start, so every project route resolves the request's
 *                              workspace, and a route not yet per workspace (`NOT_YET`) answers 409
 *                              `not_per_workspace_yet` naming its slice.
 *
 * Not for a deployment that already holds the deployment's own projects: that one turns the seam on only through the
 * migration's cut-over (3h-S12b, M3), which sets the same flag once its rows are in `default`. Read from CDK context
 * like `inferenceScope`; an unknown value throws, so a typo never deploys a half-switched app. Off sets nothing, so a
 * default deployment's templates do not move.
 *
 * Recorded per deployment (3h-S12a-2a), as an operator's local, uncommitted edit (a committed record would ship to
 * every clone; lib/test-support/synth-app.ts leaves the key out of the fixtures' context): `"workspacesNative":
 * {"b": true}` in `voc-datalake/cdk.context.json`, keyed by
 * the deployment prefix (`"(no prefix)"` for the deployment without one), because one checkout deploys several
 * (docs/deployment.md, "Two Deployments"). Without a `-c`, CDK reads the record as the context itself and the current
 * prefix's key decides (absent: off). bin/voc-datalake.ts checks a `-c` against the file's record for the current
 * prefix (`workspacesNativeSwitch`) and hands the answer to the aspect: a `-c` that contradicts it fails the synth,
 * naming the key to edit; on from `-c` alone, the synth warns. What the record guards against is only an explicit
 * `-c workspacesNative=false`: a fresh clone, a branch switch, a dropped key or `cdk context --clear` still turn the
 * seam off silently, and on a born deployment the next creates then land in the deployment's `PROJECT#` rows. A
 * record the synth could not lose (a per-prefix SSM parameter the stack writes, read back by a context lookup) is a
 * follow-up.
 * With it on, the projects API refuses a request that names no workspace (409 `workspace_required`).
 *
 * The deployment's other shared stores (people, a Promote, the automations) are not split by it
 * (project_request_scope.py `SHARED_STORES_SPLIT`): a write to them from any workspace, default included, stays
 * refused.
 */
import { existsSync, readFileSync } from 'node:fs';
import * as cdk from 'aws-cdk-lib';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import type { IConstruct } from 'constructs';
import { z } from 'zod';

import { validateDeploymentPrefix } from './naming';

const CONTEXT_KEY = 'workspacesNative';
/** LOCKSTEP with lambda/shared/project_request_scope.py `RESOLVE_ENV` and its one value, `RESOLVE_ON`. */
export const PROJECTS_RESOLVE_ENV = 'PROJECTS_RESOLVE';
export const PROJECTS_RESOLVE_ON = 'true';

/** A raw context value: absent, empty, `false` or `'false'` → off; `true` or `'true'` → on; anything else throws. */
export function parseWorkspacesNative(raw: unknown): boolean {
  if (raw === undefined || raw === null || raw === '' || raw === false || raw === 'false') return false;
  if (raw === true || raw === 'true') return true;
  throw new Error(`Invalid -c ${CONTEXT_KEY}=${JSON.stringify(raw)}: expected true or false.`);
}

/** The record's key for the deployment without a prefix (no prefix can take it: a prefix starts with a letter). */
export const UNPREFIXED_KEY = '(no prefix)';
const FILE = 'voc-datalake/cdk.context.json';

function recordKey(prefix: string | undefined): string {
  return prefix ?? UNPREFIXED_KEY;
}

function deploymentOf(prefix: string | undefined): string {
  return prefix === undefined ? 'the deployment without a prefix' : `the deployment with prefix ${prefix}`;
}

/** The value cdk.context.json records for `prefix` (undefined: no record, or none for it); a record that is not keyed
 *  by prefix, or a value that is not a boolean, throws, naming the file. */
function recordedFor(record: unknown, prefix: string | undefined): boolean | undefined {
  if (record === undefined) return undefined;
  const parsed = z.record(z.string(), z.unknown()).safeParse(record);
  if (!parsed.success) {
    throw new Error(`Invalid "${CONTEXT_KEY}" in ${FILE}: ${JSON.stringify(record)}. Record the switch per ` +
      `deployment prefix, e.g. {"b": true}, with "${UNPREFIXED_KEY}" for the deployment without one.`);
  }
  const value = parsed.data[recordKey(prefix)];
  if (value === undefined || value === true || value === false) return value;
  throw new Error(`Invalid "${CONTEXT_KEY}": {"${recordKey(prefix)}": ${JSON.stringify(value)}} in ${FILE}: ` +
    'expected true or false.');
}

function contradiction(prefix: string | undefined, recorded: boolean): string {
  const undo = recorded ? ' Turning it off strands every project already in a workspace, and new ones land in the ' +
    "deployment's PROJECT# rows." : '';
  return `-c ${CONTEXT_KEY}=${String(!recorded)} contradicts ${FILE}, which records "${CONTEXT_KEY}": ` +
    `{"${recordKey(prefix)}": ${String(recorded)}} for ${deploymentOf(prefix)}. To change it, edit or remove that ` +
    `key and deploy without the -c.${undo}`;
}

/** What a synth says when the switch is on from `-c` alone for `prefix`. */
export function unrecordedNote(prefix: string | undefined): string {
  return `-c ${CONTEXT_KEY}=true is given on the command line only, for ${deploymentOf(prefix)}: record ` +
    `"${CONTEXT_KEY}": {"${recordKey(prefix)}": true} in ${FILE} for this prefix, or a later deploy without the -c ` +
    'turns the projects seam off again.';
}

/** cdk.context.json's own `workspacesNative` (`file`); undefined when the file or the key is absent. */
export function recordedWorkspacesNative(file: string): unknown {
  if (!existsSync(file)) return undefined;
  const raw: unknown = JSON.parse(readFileSync(file, 'utf8'));
  const parsed = z.record(z.string(), z.unknown()).safeParse(raw);
  return parsed.success ? parsed.data[CONTEXT_KEY] : undefined;
}

/**
 * The one decision of the switch for the deployment with `prefix`: `context` is the value the synth runs with, a
 * `-c` or, without one, cdk.context.json's record itself; `recorded` the file's own (`recordedWorkspacesNative`,
 * undefined where it is not read). A `-c` that contradicts the record for this prefix throws, naming the key to edit;
 * `unrecorded`: on from `-c` alone, which a later deploy could drop.
 */
export function workspacesNativeSwitch(context: unknown, recorded: unknown,
  prefix: string | undefined): { on: boolean; unrecorded: boolean } {
  const kept = recordedFor(recorded, prefix);
  if (typeof context === 'object' && context !== null) {
    // No -c: CDK read cdk.context.json's record as the context itself.
    return { on: recordedFor(context, prefix) === true, unrecorded: false };
  }
  const on = parseWorkspacesNative(context);
  if (context !== undefined && kept !== undefined && kept !== on) throw new Error(contradiction(prefix, kept));
  return { on, unrecorded: on && kept !== true };
}

/** Whether `scope`'s app turned the projects seam on, from its context alone (a fixture's app; bin/ passes its own). */
function workspacesNativeOf(scope: IConstruct): boolean {
  const prefix = validateDeploymentPrefix(scope.node.tryGetContext('deploymentPrefix'));
  return workspacesNativeSwitch(scope.node.tryGetContext(CONTEXT_KEY), undefined, prefix).on;
}

/** Every Lambda, Python and Node alike: a missed reader would stay on the deployment's rows while the others split. */
class ProjectsResolveEnvAspect implements cdk.IAspect {
  visit(node: IConstruct): void {
    if (node instanceof lambda.Function) node.addEnvironment(PROJECTS_RESOLVE_ENV, PROJECTS_RESOLVE_ON);
  }
}

/** Set `PROJECTS_RESOLVE=true` on every function under `scope` when the switch is on (`on`, as bin/ decided it;
 *  else the scope's context, by the same `workspacesNativeSwitch`); a no-op when off. */
export function applyWorkspacesNativeEnv(scope: IConstruct, on: boolean = workspacesNativeOf(scope)): void {
  if (!on) return;
  cdk.Aspects.of(scope).add(new ProjectsResolveEnvAspect());
}
