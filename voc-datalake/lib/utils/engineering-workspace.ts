/**
 * The engineering agents' scope (docs/multi-workspace.md "3g3-c", Option A: at the migration's cut-over the
 * engineering agents become the default workspace's).
 *
 *   (absent)                              the scope `default`: every engineering key as it always was, and nothing in
 *                                         any template moves (app-baseline.test.ts pins it).
 *   -c engineeringWorkspace=ws_<26>       the default workspace's id, at the migration's cut-over, once the
 *                                         deployment's engineering data has been copied into it (M2) and no
 *                                         engineering run is in flight (M3's quiescence).
 *
 * The engineering module keys its data under one scope: `WS#<scope>#…` in voc-engineering, `ws/<scope>/…` in
 * voc-eng-workspace, `CONNECTIONS#<scope>…`, `ISSUE_RUN#<scope>` and `ISSUE_TRIAGE#<scope>` in voc-agents. The code
 * reads it once at import from `ENGINEERING_WORKSPACE` (lambda/shared/engineering_scope.py, which
 * lambda/engineering/connectors/identity.py `WORKSPACE` reads too; the runtime hands it to every agent's session,
 * runtime/interface.py). With the flag, this sets that variable on every Lambda (every function rather than a list of
 * readers: shared/ modules of the Agents API, the heartbeat and voc-retention read it as well, and a missed reader
 * would key its rows under `default` while the others moved).
 *
 * The grants take the scope as a plain value where each is built: `engineeringScopeOf(construct)` (and the key
 * patterns built from it, core-buckets.ts `engineeringKeysOf`), read from the construct's CDK context. No token and no
 * rewrite after resolution: CDK's statement merging, its policy size estimates and its overflow split into managed
 * policies all see the id's real spelling, and without the flag every pattern is the literal `default` one, so the
 * default synth is byte for byte as before.
 *
 * A Deny that names the scope names both spellings with the flag (`engineeringDenyScopesOf`): the rows and objects
 * under `default` that M2 copies stay where they are, and stay write-denied as they were.
 *
 * Recorded like `workspacesNative` (lib/utils/workspaces-native.ts): per deployment prefix in cdk.context.json
 * (`"engineeringWorkspace": {"b": "ws_…"}`, an operator's local edit), checked here against a `-c`
 * (`engineeringWorkspaceSwitch`), and once deployed in SSM (engineering-workspace-record.ts), so a later synth that
 * drops the flag, or names another id, stops.
 */
import { existsSync, readFileSync } from 'node:fs';
import * as cdk from 'aws-cdk-lib';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import type { IConstruct } from 'constructs';
import { z } from 'zod';

import { validateDeploymentPrefix } from './naming';

/** The context key. */
export const ENGINEERING_WORKSPACE_CONTEXT_KEY = 'engineeringWorkspace';
/** LOCKSTEP with lambda/shared/engineering_scope.py `ENGINEERING_WORKSPACE_ENV`. */
const ENGINEERING_WORKSPACE_ENV = 'ENGINEERING_WORKSPACE';
/** The scope without the flag. LOCKSTEP with lambda/shared/engineering_scope.py `DEFAULT_ENGINEERING_SCOPE`. */
export const DEFAULT_ENGINEERING_SCOPE = 'default';
/** LOCKSTEP with lambda/shared/workspace_ids.py `WORKSPACE_ID_TEXT`: `ws_` + a ULID, the first character 0-7. */
export const WORKSPACE_ID = /^ws_[0-7][0-9A-HJKMNP-TV-Z]{25}$/;
/** The record's key for the deployment without a prefix (as workspaces-native.ts `UNPREFIXED_KEY`). */
const UNPREFIXED_KEY = '(no prefix)';
const FILE = 'voc-datalake/cdk.context.json';

/** A raw context value: absent or empty → undefined (the scope `default`); a workspace id → it; anything else throws. */
export function parseEngineeringWorkspace(raw: unknown): string | undefined {
  if (raw === undefined || raw === null || raw === '') return undefined;
  if (typeof raw === 'string' && WORKSPACE_ID.test(raw)) return raw;
  throw new Error(`Invalid -c ${ENGINEERING_WORKSPACE_CONTEXT_KEY}=${JSON.stringify(raw)}: expected the default ` +
    "workspace's id (ws_ and 26 Crockford base32 characters, the first 0-7), or leave it out for the scope default.");
}

const recordKey = (prefix: string | undefined): string => prefix ?? UNPREFIXED_KEY;

/** `the deployment without a prefix` / `the deployment with prefix <p>`. */
export function deploymentOf(prefix: string | undefined): string {
  return prefix === undefined ? 'the deployment without a prefix' : `the deployment with prefix ${prefix}`;
}

/** The id cdk.context.json records for `prefix` (undefined: no record, or none for it); a record that is not keyed by
 *  prefix, or a value that is not a workspace id, throws, naming the file. */
function recordedFor(record: unknown, prefix: string | undefined): string | undefined {
  if (record === undefined) return undefined;
  const parsed = z.record(z.string(), z.unknown()).safeParse(record);
  if (!parsed.success) {
    throw new Error(`Invalid "${ENGINEERING_WORKSPACE_CONTEXT_KEY}" in ${FILE}: ${JSON.stringify(record)}. Record ` +
      `the default workspace's id per deployment prefix, e.g. {"b": "ws_…"}, with "${UNPREFIXED_KEY}" for the ` +
      'deployment without one.');
  }
  const value = parsed.data[recordKey(prefix)];
  if (value === undefined || (typeof value === 'string' && WORKSPACE_ID.test(value))) return value;
  throw new Error(`Invalid "${ENGINEERING_WORKSPACE_CONTEXT_KEY}": {"${recordKey(prefix)}": ${JSON.stringify(value)}} ` +
    `in ${FILE}: expected the default workspace's id.`);
}

/** What a synth says when the id is given from `-c` alone for `prefix`. */
export function unrecordedEngineeringNote(prefix: string | undefined, id: string): string {
  return `-c ${ENGINEERING_WORKSPACE_CONTEXT_KEY}=${id} is given on the command line only, for ${deploymentOf(prefix)}: ` +
    `record "${ENGINEERING_WORKSPACE_CONTEXT_KEY}": {"${recordKey(prefix)}": "${id}"} in ${FILE} for this prefix, or ` +
    'a later CLI deploy without the -c is refused (the deployed record names the id), and a run that reads nothing ' +
    "(no account, not the CDK CLI) puts the engineering agents back on the scope default.";
}

/** cdk.context.json's own `engineeringWorkspace` (`file`); undefined when the file or the key is absent. */
export function recordedEngineeringWorkspace(file: string): unknown {
  if (!existsSync(file)) return undefined;
  const raw: unknown = JSON.parse(readFileSync(file, 'utf8'));
  const parsed = z.record(z.string(), z.unknown()).safeParse(raw);
  return parsed.success ? parsed.data[ENGINEERING_WORKSPACE_CONTEXT_KEY] : undefined;
}

/**
 * The one decision of the scope for the deployment with `prefix` (workspaces-native.ts `workspacesNativeSwitch`'s
 * pattern): `context` is the value the synth runs with, a `-c` or, without one, cdk.context.json's record itself;
 * `recorded` the file's own (`recordedEngineeringWorkspace`, undefined where it is not read). A `-c` that contradicts
 * the record for this prefix throws, naming the key to edit; `unrecorded`: an id from `-c` alone, which a later
 * deploy could drop.
 */
export function engineeringWorkspaceSwitch(context: unknown, recorded: unknown,
  prefix: string | undefined): { id: string | undefined; unrecorded: boolean } {
  const kept = recordedFor(recorded, prefix);
  if (typeof context === 'object' && context !== null) {
    // No -c: CDK read cdk.context.json's record as the context itself.
    return { id: recordedFor(context, prefix), unrecorded: false };
  }
  const id = parseEngineeringWorkspace(context);
  if (context !== undefined && kept !== undefined && kept !== id) {
    throw new Error(`-c ${ENGINEERING_WORKSPACE_CONTEXT_KEY}=${String(context)} contradicts ${FILE}, which records ` +
      `"${ENGINEERING_WORKSPACE_CONTEXT_KEY}": {"${recordKey(prefix)}": "${kept}"} for ${deploymentOf(prefix)}. ` +
      'The engineering agents keep their data under that id once it is deployed: to change it, edit or remove that ' +
      'key and deploy without the -c.');
  }
  return { id, unrecorded: id !== undefined && kept !== id };
}

/** The id `scope`'s app names (undefined: the scope `default`), from its context alone, by the same switch. */
export function engineeringWorkspaceOf(scope: IConstruct): string | undefined {
  const prefix = validateDeploymentPrefix(scope.node.tryGetContext('deploymentPrefix'));
  return engineeringWorkspaceSwitch(scope.node.tryGetContext(ENGINEERING_WORKSPACE_CONTEXT_KEY), undefined, prefix).id;
}

/** The engineering scope `scope`'s grants name: the default workspace's id with the flag, else `default`. */
export function engineeringScopeOf(scope: IConstruct): string {
  return engineeringWorkspaceOf(scope) ?? DEFAULT_ENGINEERING_SCOPE;
}

/** The scopes a Deny names: `default`, and with the flag the id too (the rows M2 leaves under `default` stay denied). */
export function engineeringDenyScopesOf(scope: IConstruct): readonly string[] {
  const id = engineeringWorkspaceOf(scope);
  return id === undefined ? [DEFAULT_ENGINEERING_SCOPE] : [DEFAULT_ENGINEERING_SCOPE, id];
}

/** Every Lambda, Python and Node alike: a missed reader would key its rows under `default` while the others moved. */
class EngineeringWorkspaceEnvAspect implements cdk.IAspect {
  constructor(private readonly workspace: string) {}

  visit(node: IConstruct): void {
    if (node instanceof lambda.Function) node.addEnvironment(ENGINEERING_WORKSPACE_ENV, this.workspace);
  }
}

/** `ENGINEERING_WORKSPACE` on every function under `scope` with the flag (`workspace`, as bin/ decided it; else the
 *  scope's context, by the same switch); a no-op without it (app-aspects.ts). */
export function applyEngineeringWorkspaceEnv(scope: IConstruct,
  workspace: string | undefined = engineeringWorkspaceOf(scope)): void {
  if (workspace === undefined) return;
  cdk.Aspects.of(scope).add(new EngineeringWorkspaceEnvAspect(workspace));
}

/** The workspace id a context flag names, or undefined without it; a value that is not a workspace id throws, naming
 *  the flag (`-c discardWorkspace`, `-c migrationDefault`: each the migration's default workspace's id). */
export function workspaceIdContextOf(scope: IConstruct, key: string): string | undefined {
  const raw: unknown = scope.node.tryGetContext(key);
  if (raw === undefined || raw === null || raw === '') return undefined;
  if (typeof raw !== 'string' || !WORKSPACE_ID.test(raw)) {
    throw new Error(`Invalid -c ${key}=${JSON.stringify(raw)}: expected the migration's ` +
      "default workspace's id (ws_ and 26 Crockford base32 characters, the first 0-7), or leave it out.");
  }
  return raw;
}
