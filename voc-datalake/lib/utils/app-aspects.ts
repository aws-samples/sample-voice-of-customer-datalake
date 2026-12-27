/**
 * The whole-app rewrites of the deployed templates, in one place: bin/voc-datalake.ts applies them to the app
 * once every stack is built, and every per-stack test fixture (lib/test-support/*-fixture.ts,
 * api-stack-template.ts) applies them to its own app, so a per-stack test asserts the template that deploys.
 *
 * In this order (registration order is the order the aspects visit a construct in):
 *
 *   0. the audit-row Denies (audit-row-guard.ts) on every role that writes one of the `auditRowTables` option (the
 *      tables holding `AUDIT#*` rows: pass VocCoreStack, or a fixture's dependency props; `{}` when the scope has none).
 *      Not an aspect: it reads the grants that exist when it is called, so before the exact-grants rewrite; then
 *      (8.00.00) the plugin config history Deny on every role that writes voc-aggregates (history-row-guard.ts);
 *      then the one-writer rows' Denies (one-writer-rows.ts, 8.00.00: the model check's row in voc-aggregates, its
 *      writer the settings API) on every other role or policy whose writes reach that row, the same way;
 *   1. every Lambda logs to its own retained log group and its role writes only that group (log-retention.ts);
 *   2. `protectData` (on unless `-c protectData=false`): every log group is retained on stack deletion;
 *   3. `-c inferenceScope=eu`: the EU inference env on every Lambda (inference-scope.ts; a no-op for `global`);
 *      then `-c customModels`: the checked registry (`CUSTOM_MODELS`) on every Lambda of a stack that grants the
 *      models, but a Claude-only role's (custom-models.ts; a no-op without the key);
 *      then `APP_VERSION` on every Lambda that names voc-aggregates (app-version-env.ts, 7.133.00: the retention
 *      windows' upgrade step reads it);
 *      then `-c workspacesNative=true`: `PROJECTS_RESOLVE=true` on every Lambda, the projects' switch
 *      (workspaces-native.ts, 3h-S12a-1; a no-op when off; bin/ passes the value it checked against
 *      cdk.context.json's per-prefix record, `workspacesNative` below, 3h-S12a-2a);
 *      then `-c engineeringWorkspace=<id>`: `ENGINEERING_WORKSPACE` on every Lambda (engineering-workspace.ts,
 *      docs/multi-workspace.md 3g3-c; a no-op without the flag; bin/ passes the id it checked against
 *      cdk.context.json's per-prefix record, `engineeringWorkspace` below). The grants take the scope where each is
 *      built (`engineeringWorkspaceOf`), not from here;
 *      then `-c workspaceDailyTokens=<n>`: the daily token cap per workspace's env and its one policy on every Lambda
 *      whose role holds the Claude grant (workspace-token-cap.ts, 8.00.00; a no-op without the flag; voc-aggregates
 *      from `auditRowTables`);
 *   4. CDK grant wildcards become the exact actions and index ARNs (exact-grants.ts). It wraps the policies that
 *      exist when it is called, so call this once, after every stack is built; and (7.618.00) an aspect of the
 *      lowest precedence wraps those CDK creates at synthesis (a role's overflow policies past IAM's inline size).
 *
 * Both switches are read from the scope's context, like bin/ reads them. The cdk-nag plugin and the reviewed
 * acknowledgements (bin/voc-datalake.ts) are NOT here: they judge the template rather than shape it, and the
 * fixtures' nag cases run without them on purpose, so that every rule can still fail there.
 */
import type { IConstruct } from 'constructs';
import { applyAuditRowGuard, auditRowGuardFor, type AuditRowTables } from './audit-row-guard';
import { applyCustomModelsEnv } from './custom-models';
import { shouldProtectData } from './data-protection';
import { applyEngineeringWorkspaceEnv } from './engineering-workspace';
import { applyExactGrants } from './exact-grants';
import { applyAppVersionEnv } from './app-version-env';
import { applyHistoryRowGuard } from './history-row-guard';
import { applyInferenceScopeEnv } from './inference-scope';
import { applyModelCheckEnforceEnv } from './model-check-enforce';
import { applyOneWriterRowGuard, oneWriterRowsFor } from './one-writer-rows';
import { applyLambdaLogRetention, applyProtectedLogRetention } from './log-retention';
import { applyWorkspacesNativeEnv } from './workspaces-native';
import { applyWorkspaceTokenCap } from './workspace-token-cap';

/** The scopes the rewrites were applied to: a second application over the same constructs would double-wrap. */
const applied = new WeakSet<IConstruct>();

/**
 * Apply every whole-app rewrite to `scope` (an app, or a fixture's stack): see the module comment. Once per tree:
 * `applyExactGrants` wraps the policies it finds, so a scope that is, contains or sits inside an already rewritten
 * scope is refused (a fixture that builds through a helper which already applied them, then applies them again).
 */
interface AppAspectsOptions {
  /** The tables holding `AUDIT#*` rows (step 0): VocCoreStack, a fixture's dependency props, or `{}`. */
  readonly auditRowTables: AuditRowTables;
  /** The projects' switch as bin/ decided it (workspaces-native.ts `workspacesNativeSwitch`); a fixture leaves it out
   *  and the scope's context decides, by the same function. */
  readonly workspacesNative?: boolean;
  /** The engineering scope's id as bin/ decided it (engineering-workspace.ts `engineeringWorkspaceSwitch`; undefined:
   *  `default`, or a fixture's, whose context decides by the same function). */
  readonly engineeringWorkspace?: string;
}

export function applyAppAspects(scope: IConstruct,
  { auditRowTables, workspacesNative, engineeringWorkspace }: AppAspectsOptions): void {
  const overlapping = [...scope.node.scopes, ...scope.node.findAll()].find((node) => applied.has(node));
  if (overlapping !== undefined) {
    throw new Error(`applyAppAspects: ${scope.node.path || '<app>'} overlaps ${overlapping.node.path || '<app>'}, already rewritten`);
  }
  applied.add(scope);
  applyAuditRowGuard(scope, auditRowGuardFor(auditRowTables));
  applyHistoryRowGuard(scope, auditRowTables.aggregatesTable);
  applyOneWriterRowGuard(scope, oneWriterRowsFor(auditRowTables));
  applyLambdaLogRetention(scope);
  applyProtectedLogRetention(scope, shouldProtectData(scope.node.tryGetContext('protectData')));
  applyInferenceScopeEnv(scope);
  applyModelCheckEnforceEnv(scope);
  applyCustomModelsEnv(scope);
  applyAppVersionEnv(scope);
  applyWorkspacesNativeEnv(scope, workspacesNative);
  applyEngineeringWorkspaceEnv(scope, engineeringWorkspace);
  applyWorkspaceTokenCap(scope, auditRowTables.aggregatesTable);
  applyExactGrants(scope);
}
