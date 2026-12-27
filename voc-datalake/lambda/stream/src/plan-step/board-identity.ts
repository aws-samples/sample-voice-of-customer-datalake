/**
 * The approver's board identity, for a think step's `search_feature_requests` only (8.00.00).
 *
 * A board route (`/feature-requests/*`, lambda/shared/engagement_identity.py `board_viewer`) knows its caller by the
 * verified token's issuer (the app user pool) and a verified email. A plan step's claims carry neither: the conductor
 * builds them from the approver's sub and username, and the step's event (Step Functions execution input and history,
 * kept 90 days) never holds an email. So the step itself asks Cognito, at the call, for the approver's account
 * (AdminGetUser on the app user pool, the role's one Cognito action: lib/stacks/plan-step-lambda.ts), and admits it
 * only when it is enabled, is the same person (its `sub` is the step's) and has a verified email. The claims built
 * here go to that one engagement call and nowhere else: never logged, never stored, never in a step's answer, never
 * offered to a write step. The global MCP server does the same for a token's minter (lambda/shared/mcp_global_tools.py
 * `board_route_claims`, api/mcp_global_handler.py `_minter_identity`): tenet 4, one rule for every caller.
 */
import { z } from 'zod';
import type { CallerClaims } from '../assistant/types.js';
import { signedPost } from '../lib/sigv4.js';

/** The claims a board route reads beyond the step's own: the app pool's issuer and the approver's verified email. */
export interface BoardClaims {
  iss: string;
  email: string;
  email_verified: 'true';
}

/** The approver's board claims now, or undefined (no such enabled account with a verified email, or Cognito failed). */
export type BoardIdentity = (claims: CallerClaims) => Promise<BoardClaims | undefined>;

/** One AdminGetUser answer's JSON, or undefined when Cognito refused or could not answer. */
export type AdminGetUser = (userPoolId: string, username: string) => Promise<unknown>;

/** A Cognito user pool id is `<region>_<id>`; a region is two letters, one or more dashed words and a number
 *  (`us-east-1`, `us-gov-west-1`). Read part by part with flat expressions, never a nested repetition. */
const POOL_SUFFIX_RE = /^[0-9A-Za-z]+$/;
const COUNTRY_RE = /^[a-z]{2}$/;
const WORD_RE = /^[a-z]+$/;
const NUMBER_RE = /^\d+$/;
const COGNITO_TIMEOUT_MS = 5000;

/** Whether `region` reads as an AWS region: two letters, one or more words, a number, joined by `-`. */
function isRegion(region: string): boolean {
  const parts = region.split('-');
  const words = parts.slice(1, -1);
  return COUNTRY_RE.test(parts[0] ?? '') && NUMBER_RE.test(parts.at(-1) ?? '') && words.length > 0
    && words.every((word) => WORD_RE.test(word));
}

/** The region of a user pool id, or undefined when it is not one. */
function poolRegion(userPoolId: string): string | undefined {
  const parts = userPoolId.split('_');
  const [region, suffix] = parts;
  if (parts.length !== 2 || region === undefined || suffix === undefined) return undefined;
  return isRegion(region) && POOL_SUFFIX_RE.test(suffix) ? region : undefined;
}

/** Cognito's regional endpoint, also the root of its token issuers. */
const cognitoEndpoint = (region: string) => `https://cognito-idp.${region}.amazonaws.com/`;

/** The app pool's token issuer (what the API Gateway authorizer hands a board route as `iss`), or undefined. */
export function appPoolIssuer(userPoolId: string): string | undefined {
  const region = poolRegion(userPoolId);
  return region === undefined ? undefined : `${cognitoEndpoint(region)}${userPoolId}`;
}

const adminGetUserSchema = z.object({
  Enabled: z.boolean().optional(),
  UserAttributes: z.array(z.object({ Name: z.string(), Value: z.string().optional() })).optional(),
});
type AdminGetUserAnswer = z.infer<typeof adminGetUserSchema>;

/** The account's lower-cased email when it is enabled, is the person `sub` names and its email is verified; else ''. */
function admittedEmail(user: AdminGetUserAnswer, sub: string): string {
  const attribute = (name: string) => user.UserAttributes?.find((entry) => entry.Name === name)?.Value;
  const verified = attribute('email_verified')?.trim().toLowerCase() === 'true';
  if (user.Enabled !== true || attribute('sub') !== sub || !verified) return '';
  return attribute('email')?.trim().toLowerCase() ?? '';
}

/** A response body's JSON, or undefined when it is not JSON. */
function parseJson(text: string): unknown {
  try {
    const parsed: unknown = JSON.parse(text);
    return parsed;
  } catch {
    return undefined;
  }
}

/** AdminGetUser over Cognito's JSON 1.1 API, SigV4-signed with the role's credentials; undefined on any refusal. */
export async function cognitoAdminGetUser(userPoolId: string, username: string): Promise<unknown> {
  const region = poolRegion(userPoolId);
  if (region === undefined) return undefined;
  const response = await signedPost({
    url: cognitoEndpoint(region),
    body: JSON.stringify({ UserPoolId: userPoolId, Username: username }),
    service: 'cognito-idp',
    region,
    headers: {
      'content-type': 'application/x-amz-json-1.1',
      'x-amz-target': 'AWSCognitoIdentityProviderService.AdminGetUser',
    },
    timeoutMs: COGNITO_TIMEOUT_MS,
  });
  // A refusal (UserNotFoundException, throttling) reads as no account: the tool answers that it is unavailable.
  return response.ok ? parseJson(await response.text()) : undefined;
}

/** Cognito could not answer: no identity is admitted (the step then acts as no board user), never a thrown step. */
const cognitoUnanswered = (): undefined => undefined;

/**
 * The step's board identity over `adminGetUser` (handler.ts wires {@link cognitoAdminGetUser}): the account named by
 * the step's username (the conductor's, re-checked before this step), or by its sub when the claims carry none,
 * admitted only when Cognito says it is enabled, its `sub` is the step's and its email is verified.
 */
export function createBoardIdentity(userPoolId: string, adminGetUser: AdminGetUser): BoardIdentity {
  const issuer = appPoolIssuer(userPoolId);
  return async (claims) => {
    if (issuer === undefined) return undefined;
    const answer = await adminGetUser(userPoolId, claims['cognito:username'] ?? claims.sub)
      .catch(cognitoUnanswered);
    const user = adminGetUserSchema.safeParse(answer);
    const email = user.success ? admittedEmail(user.data, claims.sub) : '';
    return email === '' ? undefined : { iss: issuer, email, email_verified: 'true' };
  };
}
