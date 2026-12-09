/**
 * The one workspace an agent's run may be in (3g3-r2: lambda/shared/agent_runs_scope.py, LOCKSTEP): the engineering
 * scope's, the default workspace's id that `ENGINEERING_WORKSPACE` names once `-c engineeringWorkspace` sets it on
 * every Lambda (lib/utils/engineering-workspace.ts). Unset, empty or `default` (the scope before the cut-over, no
 * workspace's id), there is none, and every workspace's plan is refused its agent steps as before.
 */

/** A workspace id's shape (`ws_` and 26 Crockford base32 characters, the first 0-7: lambda/shared/workspace_ids.py). */
const WORKSPACE_ID = /^ws_[0-7][0-9A-HJKMNP-TV-Z]{25}$/;

/** The workspace runs may be in, read from `environ` (the Lambda's own by default), or undefined for none. */
export function runsWorkspace(environ: Readonly<Record<string, string | undefined>> = process.env): string | undefined {
  // As shared/engineering_scope.py reads it (3g3-r2d): the value as it is, never trimmed, so both sides agree.
  const value = environ.ENGINEERING_WORKSPACE;
  return value !== undefined && WORKSPACE_ID.test(value) ? value : undefined;
}
