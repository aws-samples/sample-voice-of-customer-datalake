/**
 * The approver's board identity for a think step's `search_feature_requests` (8.00.00, board-identity.ts): asked of
 * Cognito at the call, admitted only for an enabled account of the step's own sub with a verified email, and built
 * into the claims a board route reads (shared/engagement_identity.py `board_viewer`: the app pool's issuer, a
 * verified, lower-cased email). Anything else, a Cognito refusal or fault included, is no identity: the tool then
 * answers that the boards are unavailable (think-board-search.test.ts).
 */
import { afterEach, describe, expect, it, vi } from 'vitest';
import { appPoolIssuer, cognitoAdminGetUser, createBoardIdentity } from './board-identity.js';

const { mockSignedPost } = vi.hoisted(() => ({
  mockSignedPost: vi.fn((_request: unknown) => Promise.resolve(new Response('{}', { status: 200 }))),
}));

vi.mock('../lib/sigv4.js', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../lib/sigv4.js')>()),
  signedPost: mockSignedPost,
}));

const POOL = 'eu-west-1_AbC123xyz';
const ISSUER = `https://cognito-idp.eu-west-1.amazonaws.com/${POOL}`;
const CLAIMS = { sub: 'sub-1', 'cognito:username': 'jane', 'cognito:groups': 'users' };

/** An AdminGetUser answer. */
const user = (overrides: { enabled?: boolean; sub?: string; email?: string; verified?: string } = {}) => ({
  Username: 'jane',
  Enabled: overrides.enabled ?? true,
  UserAttributes: [
    { Name: 'sub', Value: overrides.sub ?? 'sub-1' },
    { Name: 'email', Value: overrides.email ?? ' Jane@Example.com ' },
    { Name: 'email_verified', Value: overrides.verified ?? 'true' },
  ],
});

function identityOver(answer: unknown) {
  const asked: [string, string][] = [];
  const identity = createBoardIdentity(POOL, (pool, username) => {
    asked.push([pool, username]);
    return answer instanceof Error ? Promise.reject(answer) : Promise.resolve(answer);
  });
  return { identity, asked };
}

afterEach(() => { mockSignedPost.mockClear(); });

describe('the board identity of a plan step', () => {
  it("is the app pool's issuer and the account's verified email, lower-cased, for an enabled account of the step's sub", async () => {
    const { identity, asked } = identityOver(user());
    expect(await identity(CLAIMS)).toStrictEqual({ iss: ISSUER, email: 'jane@example.com', email_verified: 'true' });
    expect(asked).toStrictEqual([[POOL, 'jane']]);
  });

  it('asks for the account by the sub when the claims carry no username', async () => {
    const { identity, asked } = identityOver(user());
    expect(await identity({ sub: 'sub-1' })).toMatchObject({ email: 'jane@example.com' });
    expect(asked).toStrictEqual([[POOL, 'sub-1']]);
  });

  it.each([
    ['a disabled account', user({ enabled: false })],
    ['an unverified email', user({ verified: 'false' })],
    ['no email', user({ email: '  ' })],
    ["another person's account (its sub is not the step's)", user({ sub: 'sub-2' })],
    ['an answer with no Enabled flag', { UserAttributes: user().UserAttributes }],
    ['no account (Cognito refused)', undefined],
    ['a malformed answer', { Enabled: 'yes', UserAttributes: 'none' }],
  ])('is none for %s', async (_case, answer) => {
    expect(await identityOver(answer).identity(CLAIMS)).toBeUndefined();
  });

  it('is none, and never throws, when Cognito fails', async () => {
    expect(await identityOver(new Error('throttled')).identity(CLAIMS)).toBeUndefined();
  });

  it('asks nothing for a pool id that is not one', async () => {
    const asked: string[] = [];
    const identity = createBoardIdentity('not-a-pool', (_pool, username) => {
      asked.push(username);
      return Promise.resolve(user());
    });
    expect(await identity(CLAIMS)).toBeUndefined();
    expect(asked).toStrictEqual([]);
    expect(appPoolIssuer('not-a-pool')).toBeUndefined();
    expect(appPoolIssuer(POOL)).toBe(ISSUER);
  });

  it('logs nothing, so the email never reaches a log line', async () => {
    const spies = (['log', 'info', 'warn', 'error', 'debug'] as const).map((level) => vi.spyOn(console, level));
    await identityOver(user()).identity(CLAIMS);
    await identityOver(new Error('throttled')).identity(CLAIMS);
    const lines = spies.flatMap((spy) => spy.mock.calls);
    for (const spy of spies) spy.mockRestore();
    expect(lines).toStrictEqual([]);
  });
});

describe("Cognito's AdminGetUser, signed", () => {
  it("posts one AdminGetUser of the pool's own region, as Cognito's JSON 1.1 API", async () => {
    mockSignedPost.mockResolvedValueOnce(new Response(JSON.stringify(user()), { status: 200 }));
    expect(await cognitoAdminGetUser(POOL, 'jane')).toStrictEqual(user());
    expect(mockSignedPost.mock.calls[0]?.[0]).toStrictEqual({
      url: 'https://cognito-idp.eu-west-1.amazonaws.com/',
      body: JSON.stringify({ UserPoolId: POOL, Username: 'jane' }),
      service: 'cognito-idp',
      region: 'eu-west-1',
      headers: {
        'content-type': 'application/x-amz-json-1.1',
        'x-amz-target': 'AWSCognitoIdentityProviderService.AdminGetUser',
      },
      timeoutMs: 5000,
    });
  });

  it('answers nothing for a refusal or a body that is not JSON', async () => {
    mockSignedPost.mockResolvedValueOnce(new Response('{"__type":"UserNotFoundException"}', { status: 400 }));
    expect(await cognitoAdminGetUser(POOL, 'gone')).toBeUndefined();
    mockSignedPost.mockResolvedValueOnce(new Response('<html>', { status: 200 }));
    expect(await cognitoAdminGetUser(POOL, 'jane')).toBeUndefined();
  });

  it('calls nothing for a pool id that is not one', async () => {
    expect(await cognitoAdminGetUser('not-a-pool', 'jane')).toBeUndefined();
    expect(mockSignedPost).not.toHaveBeenCalled();
  });
});
