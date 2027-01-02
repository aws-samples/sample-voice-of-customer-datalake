/**
 * Lambda event parsing and caller identity.
 *
 * API Gateway REST (Cognito user-pool authorizer) delivers the token claims as
 * strings under `requestContext.authorizer.claims`. `cognito:groups` arrives as
 * a single string, either bracketed and space-separated (`"[admins users]"`)
 * or comma-separated (`"admins,users"`), depending on the integration.
 *
 * Identity fails closed: no usable `sub` is an UnauthorizedError, never an
 * anonymous run, and neither is a token issued to another app client of the
 * pool (an MCP OAuth client, app-client.ts).
 */
import { z } from 'zod';
import type { CallerClaims } from '../types.js';
import { requireAppClient } from './app-client.js';
import { UnauthorizedError } from './errors.js';

const lambdaEventSchema = z.object({
  body: z.string().nullish(),
  isBase64Encoded: z.boolean().optional(),
  headers: z.record(z.string(), z.string().optional()).nullish(),
  requestContext: z.object({
    authorizer: z.object({
      claims: z.record(z.string(), z.unknown()).optional(),
    }).loose().nullish(),
  }).loose().optional(),
}).loose();

export type LambdaEvent = z.infer<typeof lambdaEventSchema>;

export function parseLambdaEvent(raw: unknown): LambdaEvent {
  const parsed = lambdaEventSchema.safeParse(raw);
  return parsed.success ? parsed.data : {};
}

/** Raw body text, decoding base64 when API Gateway flagged it. */
export function getBodyText(event: LambdaEvent): string {
  const body = event.body ?? '';
  return event.isBase64Encoded === true ? Buffer.from(body, 'base64').toString('utf8') : body;
}

function claimString(claims: Record<string, unknown>, key: string): string | undefined {
  const value = claims[key];
  return typeof value === 'string' && value.trim().length > 0 ? value : undefined;
}

/**
 * The request's `X-Workspace-Id` header as it came (HTTP header names are case-insensitive); undefined when absent.
 * Nothing is judged here: the value is forwarded as the domain call's own `X-Workspace-Id`, and each domain Lambda
 * answers it exactly as it answers the caller's own request (lambda/shared/workspace.py trims it: 400 for a blank or
 * missing one, the one 404 for a malformed id, a workspace that does not exist or one the caller is not a member of).
 */
function requestWorkspace(event: LambdaEvent): string | undefined {
  for (const [name, value] of Object.entries(event.headers ?? {})) {
    if (name.toLowerCase() === 'x-workspace-id' && typeof value === 'string') return value;
  }
  return undefined;
}

/** The workspace id the request names: its `X-Workspace-Id` trimmed, or undefined for none or a blank one, as
 *  lambda/shared/deployment_freeze.py `named_workspace` reads it. A blank one names none: the freeze is read for the
 *  deployment's scope, and its run is refused either way (session/workspace-member.ts `resolveRunMember`, the
 *  APIs' 400). One difference from the Python copy: this reads `headers` only, while shared/http_cache.py
 *  `request_header` falls back to `multiValueHeaders`. A run whose header only `multiValueHeaders` carried would be
 *  read here as the deployment's, so it is refused under the freeze, never let through (fail closed). */
export function headerWorkspace(event: LambdaEvent): string | undefined {
  const named = requestWorkspace(event)?.trim() ?? '';
  return named === '' ? undefined : named;
}

/** Only these claims are forwarded to internal API invocations, with the request's workspace (`voc:workspace`). */
export function extractCallerClaims(event: LambdaEvent): CallerClaims {
  const claims = event.requestContext?.authorizer?.claims ?? {};
  const sub = claimString(claims, 'sub');
  if (!sub) {
    throw new UnauthorizedError('Authenticated user identity is required');
  }
  // Before any claim is trusted: a token of an MCP OAuth client (same pool) is not an app session.
  requireAppClient(claims);
  const groups = claimString(claims, 'cognito:groups');
  const username = claimString(claims, 'cognito:username');
  const email = claimString(claims, 'email');
  const issuer = claimString(claims, 'iss');
  const emailVerified = claimString(claims, 'email_verified');
  const workspace = requestWorkspace(event);
  return {
    sub,
    ...(groups ? { 'cognito:groups': groups } : {}),
    ...(username ? { 'cognito:username': username } : {}),
    ...(email ? { email } : {}),
    ...(issuer ? { iss: issuer } : {}),
    ...(emailVerified ? { email_verified: emailVerified } : {}),
    ...(workspace === undefined ? {} : { 'voc:workspace': workspace }),
  };
}

/** Split the API Gateway group string into names. */
export function parseGroups(groups: string | undefined): string[] {
  if (!groups) return [];
  return groups
    .replaceAll(/[[\]]/g, ' ')
    .split(/[\s,]/)
    .filter((group) => group.length > 0);
}

/** In the deployment's `admins` group: the scope's admin outside a workspace, and the user directory's in every scope
 *  (contract.ts `AdminRights`); inside a workspace its admin is the caller's own role there
 *  (session/workspace-member.ts `resolveRunMember`). */
export function isAdminCaller(claims: Pick<CallerClaims, 'cognito:groups'>): boolean {
  return parseGroups(claims['cognito:groups']).includes('admins');
}
