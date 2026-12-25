/**
 * The engineering scope's workspace (3g3-r2: lambda/shared/agent_runs_scope.py, LOCKSTEP): the default workspace's id
 * that `ENGINEERING_WORKSPACE` names once `-c engineeringWorkspace` sets it on every Lambda
 * (lib/utils/engineering-workspace.ts). Unset, empty or `default` (the scope before the cut-over, no workspace's id),
 * there is none. The assistant's transport names it on the engineering family's calls only
 * (tools/internal-api.ts); a general agent runs in its own workspace (8.00.00), and no plan step is refused for it
 * (agent-route-rules.ts).
 */

/** A workspace id's shape (`ws_` and 26 Crockford base32 characters, the first 0-7: lambda/shared/workspace_ids.py). */
const WORKSPACE_ID = /^ws_[0-7][0-9A-HJKMNP-TV-Z]{25}$/;

/** The engineering scope's workspace, read from `environ` (the Lambda's own by default), or undefined for none. */
export function runsWorkspace(environ: Readonly<Record<string, string | undefined>> = process.env): string | undefined {
  // As shared/engineering_scope.py reads it (3g3-r2d): the value as it is, never trimmed, so both sides agree.
  const value = environ.ENGINEERING_WORKSPACE;
  return value !== undefined && WORKSPACE_ID.test(value) ? value : undefined;
}
