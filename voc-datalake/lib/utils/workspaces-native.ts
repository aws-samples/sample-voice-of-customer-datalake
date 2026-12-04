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
 * default deployment's templates do not move. Give it on every later deploy too: a deploy without it turns the seam
 * off again. The deployment's other shared stores (people, a Promote, the automations) are not split by it
 * (project_request_scope.py `SHARED_STORES_SPLIT`): a write to them from any workspace, default included, stays
 * refused.
 */
import * as cdk from 'aws-cdk-lib';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import type { IConstruct } from 'constructs';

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

/** Whether `scope`'s app turned the projects seam on. */
function workspacesNativeOf(scope: IConstruct): boolean {
  return parseWorkspacesNative(scope.node.tryGetContext(CONTEXT_KEY));
}

/** Every Lambda, Python and Node alike: a missed reader would stay on the deployment's rows while the others split. */
class ProjectsResolveEnvAspect implements cdk.IAspect {
  visit(node: IConstruct): void {
    if (node instanceof lambda.Function) node.addEnvironment(PROJECTS_RESOLVE_ENV, PROJECTS_RESOLVE_ON);
  }
}

/** Set `PROJECTS_RESOLVE=true` on every function under `scope` when the switch is on (a no-op when off). */
export function applyWorkspacesNativeEnv(scope: IConstruct): void {
  if (!workspacesNativeOf(scope)) return;
  cdk.Aspects.of(scope).add(new ProjectsResolveEnvAspect());
}
