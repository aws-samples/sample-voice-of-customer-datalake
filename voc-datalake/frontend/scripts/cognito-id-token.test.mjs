#!/usr/bin/env node

/**
 * Tests for cognito-id-token.mjs, the SRP sign-in test-api.sh uses now that the web client refuses
 * USER_PASSWORD_AUTH (8.00.00): the requests carry SRP values and never the password, a sign-in that needs another
 * step or that Cognito refuses fails without printing the password, and the command prints the id token alone.
 *
 * Run: node --test scripts/cognito-id-token.test.mjs
 */

import { strict as assert } from 'node:assert'
import { spawnSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { describe, it } from 'node:test'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { SrpSignInError, parseArgs, srpIdToken } from './cognito-id-token.mjs'
import { FAKE_ID_TOKEN, fakeCognito } from './cognito-srp-fake.mjs'

const POOL = 'eu-west-1_AbC123xyz'
const CLIENT = '1example23456789abcdefghij'
// A fresh value each run: the checks look for it in every request and every line printed.
const PASSWORD = `Aa1!-${randomUUID()}`
const INPUT = { userPoolId: POOL, clientId: CLIENT, username: 'deployment-test', password: PASSWORD }

/** Runs `run` with the fake Cognito as the global fetch; answers its recorded calls. */
async function withFake(scenario, run) {
  const fake = fakeCognito(scenario)
  const realFetch = globalThis.fetch
  globalThis.fetch = fake.fetch
  try {
    await run()
  } finally {
    globalThis.fetch = realFetch
  }
  return fake.calls
}

function assertNoPasswordSent(calls) {
  assert.ok(calls.length > 0, 'Cognito was called')
  for (const call of calls) assert.ok(!call.body.includes(PASSWORD), `${call.target} carried the password`)
}

describe('parseArgs', () => {
  it('reads the pool, the client and the username from the arguments and the password from the environment', () => {
    assert.deepEqual(parseArgs([POOL, CLIENT, ' deployment-test '], { VOC_TEST_PASS: PASSWORD }), INPUT)
  })

  for (const [name, argv, env, pattern] of [
    ['a malformed pool id', ['not-a-pool', CLIENT, 'u'], { VOC_TEST_PASS: PASSWORD }, /user pool id/],
    ['a malformed client id', [POOL, 'Bad Client', 'u'], { VOC_TEST_PASS: PASSWORD }, /app client id/],
    ['no username', [POOL, CLIENT, '  '], { VOC_TEST_PASS: PASSWORD }, /username/],
    ['no password', [POOL, CLIENT, 'u'], {}, /VOC_TEST_PASS/],
  ]) {
    it(`refuses ${name}`, () => {
      assert.throws(() => parseArgs(argv, env), (error) => error instanceof SrpSignInError && pattern.test(error.message))
    })
  }
})

// One Amplify singleton per process: the cases that end without tokens run before the one that signs in.
describe('srpIdToken', () => {
  it('refuses a sign-in that needs a new password, naming the step', async () => {
    const calls = await withFake('newPassword', async () => {
      await assert.rejects(srpIdToken(INPUT), (error) => error instanceof SrpSignInError
        && error.message.includes('CONFIRM_SIGN_IN_WITH_NEW_PASSWORD_REQUIRED') && !error.message.includes(PASSWORD))
    })
    assertNoPasswordSent(calls)
  })

  it('reports Cognito\'s refusal by name, never with the password', async () => {
    const calls = await withFake('refused', async () => {
      await assert.rejects(srpIdToken(INPUT), (error) => error instanceof SrpSignInError
        && error.message.includes('NotAuthorizedException') && !error.message.includes(PASSWORD))
    })
    assertNoPasswordSent(calls)
  })

  it('signs in with USER_SRP_AUTH, sends only SRP values, and answers the id token', async () => {
    let token = ''
    const calls = await withFake('done', async () => { token = await srpIdToken(INPUT) })
    assert.equal(token, FAKE_ID_TOKEN)
    assert.deepEqual(calls.map((call) => call.target), [
      'AWSCognitoIdentityProviderService.InitiateAuth',
      'AWSCognitoIdentityProviderService.RespondToAuthChallenge',
    ])
    for (const call of calls) assert.equal(new URL(call.url).hostname, 'cognito-idp.eu-west-1.amazonaws.com')
    const [initiate, respond] = calls.map((call) => JSON.parse(call.body))
    assert.equal(initiate.AuthFlow, 'USER_SRP_AUTH')
    assert.equal(initiate.ClientId, CLIENT)
    assert.deepEqual(Object.keys(initiate.AuthParameters).sort(), ['SRP_A', 'USERNAME'])
    assert.equal(respond.ChallengeName, 'PASSWORD_VERIFIER')
    assert.ok(!('PASSWORD' in respond.ChallengeResponses))
    assert.match(respond.ChallengeResponses.PASSWORD_CLAIM_SIGNATURE, /^[A-Za-z0-9+/=]+$/)
    assertNoPasswordSent(calls)
  })
})

describe('the command', () => {
  const script = fileURLToPath(new URL('cognito-id-token.mjs', import.meta.url))
  const fakeUrl = pathToFileURL(fileURLToPath(new URL('cognito-srp-fake.mjs', import.meta.url))).href
  const preload = (scenario) => {
    const source = `import { fakeCognito } from ${JSON.stringify(fakeUrl)}; globalThis.fetch = fakeCognito(${JSON.stringify(scenario)}).fetch;`
    return `data:text/javascript,${encodeURIComponent(source)}`
  }
  const run = (scenario, argv, env) => spawnSync(process.execPath, ['--import', preload(scenario), script, ...argv],
    { encoding: 'utf8', env: { PATH: process.env.PATH, ...env } })

  it('prints the id token alone on stdout', () => {
    const result = run('done', [POOL, CLIENT, 'deployment-test'], { VOC_TEST_PASS: PASSWORD })
    assert.equal(result.status, 0, result.stderr)
    assert.equal(result.stdout, `${FAKE_ID_TOKEN}\n`)
  })

  it('exits 1 with the reason on stderr and nothing on stdout, never echoing the password', () => {
    const result = run('refused', [POOL, CLIENT, 'deployment-test'], { VOC_TEST_PASS: PASSWORD })
    assert.equal(result.status, 1)
    assert.equal(result.stdout, '')
    assert.match(result.stderr, /NotAuthorizedException/)
    assert.ok(!result.stderr.includes(PASSWORD))
  })
})
