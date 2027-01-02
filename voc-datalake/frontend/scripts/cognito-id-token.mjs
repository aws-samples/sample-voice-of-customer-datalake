#!/usr/bin/env node

/**
 * @fileoverview Signs a test user in to the app user pool with SRP and prints their Cognito id token.
 *
 * The web app client allows SRP (`ALLOW_USER_SRP_AUTH`), choice-based sign-in (`ALLOW_USER_AUTH`) and refresh only
 * (lib/stacks/core-auth.ts, 8.00.00): never the plain-password `USER_PASSWORD_AUTH` flow, so
 * `aws cognito-idp initiate-auth --auth-flow USER_PASSWORD_AUTH` is refused. AWS recommends SRP, which "doesn't send
 * any passwords over the network" (https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-authentication-flow-methods.html).
 * The AWS CLI and SDKs do not compute SRP values; Amplify does, so this script runs the SPA's own sign-in
 * (aws-amplify, already a dependency of this package) in Node: the password stays in this process and Cognito
 * receives only `SRP_A` and the password claim signature.
 *
 * Used by voc-datalake/scripts/test-api.sh and the manual API tests in the steering (coding-standards.md).
 *
 * Usage: VOC_TEST_PASS=… node scripts/cognito-id-token.mjs <userPoolId> <clientId> <username>
 * The password is read from the environment only (another local user can read a process's argv). The id token
 * goes to stdout, everything else to stderr. Exit 0 with a token, 1 otherwise (the reason, never the password, on
 * stderr). A sign-in that needs another step (a new password, an authenticator-app code with -c requireMfa=true)
 * stops with that step's name: finish it once in the web app, then run this again.
 */

import { Amplify } from 'aws-amplify'
import { fetchAuthSession, signIn } from 'aws-amplify/auth'
import { pathToFileURL } from 'node:url'

const USER_POOL_ID = /^[a-z]{2}(-[a-z]+)+-\d_[0-9A-Za-z]+$/
const CLIENT_ID = /^[0-9a-z]+$/

/** A sign-in that did not end with an id token; its message never holds the password. */
export class SrpSignInError extends Error {
  constructor(message) {
    super(message)
    this.name = 'SrpSignInError'
  }
}

/** The arguments, checked: a malformed pool or client id is refused before any call. */
export function parseArgs(argv, env) {
  const [userPoolId = '', clientId = '', username = ''] = argv
  if (!USER_POOL_ID.test(userPoolId)) throw new SrpSignInError('The first argument must be the user pool id (VocCoreStack output UserPoolId).')
  if (!CLIENT_ID.test(clientId)) throw new SrpSignInError('The second argument must be the app client id (VocCoreStack output UserPoolClientId).')
  if (username.trim() === '') throw new SrpSignInError('The third argument must be the username.')
  const password = env.VOC_TEST_PASS ?? ''
  if (password === '') throw new SrpSignInError('Set VOC_TEST_PASS to the user\'s password, e.g.  read -rs VOC_TEST_PASS && export VOC_TEST_PASS')
  return { userPoolId, clientId, username: username.trim(), password }
}

/**
 * Signs in with SRP (`USER_SRP_AUTH`, Amplify's default flow) and answers the id token.
 * @throws SrpSignInError when Cognito asks for another step, or with Cognito's own error name and message
 */
export async function srpIdToken({ userPoolId, clientId, username, password }) {
  Amplify.configure({ Auth: { Cognito: { userPoolId, userPoolClientId: clientId } } })
  let output
  try {
    output = await signIn({ username, password, options: { authFlowType: 'USER_SRP_AUTH' } })
  } catch (error) {
    const name = error instanceof Error ? error.name : 'Error'
    const message = error instanceof Error ? error.message : String(error)
    throw new SrpSignInError(`Sign-in refused: ${name}: ${message}`)
  }
  const step = output.nextStep.signInStep
  if (step !== 'DONE') throw new SrpSignInError(`Sign-in needs another step: ${step}. Finish it in the web app, then run this again.`)
  const token = (await fetchAuthSession()).tokens?.idToken?.toString()
  if (token === undefined || token === '') throw new SrpSignInError('Cognito answered no id token.')
  return token
}

async function main() {
  // stdout carries the token alone: any library output goes to stderr.
  console.log = console.error
  console.info = console.error
  try {
    process.stdout.write(`${await srpIdToken(parseArgs(process.argv.slice(2), process.env))}\n`)
  } catch (error) {
    process.stderr.write(`${error instanceof SrpSignInError ? error.message : 'Sign-in failed.'}\n`)
    process.exitCode = 1
  }
}

if (process.argv[1] !== undefined && import.meta.url === pathToFileURL(process.argv[1]).href) await main()
