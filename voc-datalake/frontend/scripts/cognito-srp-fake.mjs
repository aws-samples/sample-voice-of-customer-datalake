/**
 * A fake Cognito user pools endpoint for cognito-id-token.test.mjs: answers InitiateAuth (USER_SRP_AUTH) with a
 * PASSWORD_VERIFIER challenge, then RespondToAuthChallenge with tokens, a further challenge or an error, and records
 * every request so the test can check what left the process.
 */

const b64url = (value) => Buffer.from(JSON.stringify(value)).toString('base64url')

// Fixed times, so a token is the same in every process: issued 2026-01-01, expiring 2100-01-01.
const ISSUED_AT = 1767225600
const EXPIRES_AT = 4102444800

/** An unsigned JWT with `claims` (Amplify reads `exp` and `iat`, never the signature). */
export function fakeJwt(claims) {
  return `${b64url({ alg: 'none' })}.${b64url({ iat: ISSUED_AT, exp: EXPIRES_AT, ...claims })}.signature`
}

export const FAKE_ID_TOKEN = fakeJwt({ sub: 'sub-1', 'cognito:username': 'deployment-test', token_use: 'id' })

const json = (status, body) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/x-amz-json-1.1' } })

const VERIFIER = {
  ChallengeName: 'PASSWORD_VERIFIER',
  ChallengeParameters: {
    SRP_B: 'abcdef0123456789'.repeat(16),
    SALT: '0123456789abcdef',
    SECRET_BLOCK: Buffer.from('secret-block').toString('base64'),
    USER_ID_FOR_SRP: 'deployment-test',
  },
}

const ANSWERS = {
  done: () => json(200, { AuthenticationResult: {
    IdToken: FAKE_ID_TOKEN,
    AccessToken: fakeJwt({ sub: 'sub-1', username: 'deployment-test', token_use: 'access' }),
    RefreshToken: 'refresh-token', ExpiresIn: 3600, TokenType: 'Bearer',
  } }),
  newPassword: () => json(200, { ChallengeName: 'NEW_PASSWORD_REQUIRED', Session: 'session-1', ChallengeParameters: { userAttributes: '{}' } }),
  refused: () => json(400, { __type: 'NotAuthorizedException', message: 'Incorrect username or password.' }),
}

/** `scenario`: what RespondToAuthChallenge answers (`done`, `newPassword` or `refused`). */
export function fakeCognito(scenario) {
  const calls = []
  const fetch = async (url, init) => {
    const headers = new Headers(init?.headers)
    const target = headers.get('x-amz-target') ?? ''
    calls.push({ url: String(url), target, body: String(init?.body ?? '') })
    if (target.endsWith('.InitiateAuth')) return json(200, VERIFIER)
    if (target.endsWith('.RespondToAuthChallenge')) return ANSWERS[scenario]()
    return json(400, { __type: 'InvalidParameterException', message: `unexpected ${target}` })
  }
  return { calls, fetch }
}
