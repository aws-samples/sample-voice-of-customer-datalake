/**
 * The app pool's sign-in service against a mocked `aws-amplify/auth`: what each call hands
 * Amplify, what reaches authStore, and how challenges, refreshes and sign-out behave.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import type { SignInOutput } from 'aws-amplify/auth'
import { fakeJwt } from '@test/fakeJwt'

const amplify = vi.hoisted(() => ({
  signIn: vi.fn(),
  confirmSignIn: vi.fn(),
  signOut: vi.fn(),
  fetchAuthSession: vi.fn(),
  resetPassword: vi.fn(),
  confirmResetPassword: vi.fn(),
  updatePassword: vi.fn(),
}))
vi.mock('aws-amplify/auth', () => amplify)

const cognitoConfig = vi.hoisted(() => ({ userPoolId: 'us-east-1_test123', clientId: 'testclientid123' }))
vi.mock('../runtimeConfig', () => ({
  getRuntimeConfig: () => ({
    apiEndpoint: 'https://api.example.com',
    cognito: { ...cognitoConfig, region: 'us-east-1' },
  }),
  isConfigLoaded: () => true,
  loadRuntimeConfig: vi.fn(),
}))

const configureAmplify = vi.hoisted(() => vi.fn())
vi.mock('../lib/amplify-config', () => ({ configureAmplify }))

const store = vi.hoisted(() => ({ setUser: vi.fn(), setTokens: vi.fn(), logout: vi.fn(), idToken: 'stored-id' }))
vi.mock('../store/authStore', () => ({ useAuthStore: { getState: () => store } }))

import {
  AuthChallengeError, NO_SESSION_AFTER_SIGN_IN, TOTP_CODE_REQUIRED, TOTP_ISSUER, TOTP_SETUP_REQUIRED,
  UNSUPPORTED_SIGN_IN_STEP, authService, isNewPasswordChallenge, totpChallengeOf,
} from './auth'

const ID_TOKEN = fakeJwt({ sub: 'sub-123', 'cognito:username': 'alice', email: 'a@example.com', 'cognito:groups': ['users'] })
const ACCESS_TOKEN = fakeJwt({ token_use: 'access' })

/** A `fetchAuthSession` answer holding tokens (only `toString()` is read). */
const sessionWithTokens = () => ({ tokens: { idToken: { toString: () => ID_TOKEN }, accessToken: { toString: () => ACCESS_TOKEN } } })

/** Amplify sign-in answers for the steps the service tells apart. */
const DONE: SignInOutput = { isSignedIn: true, nextStep: { signInStep: 'DONE' } }
const NEW_PASSWORD: SignInOutput = {
  isSignedIn: false, nextStep: { signInStep: 'CONFIRM_SIGN_IN_WITH_NEW_PASSWORD_REQUIRED' },
}
const TOTP: SignInOutput = { isSignedIn: false, nextStep: { signInStep: 'CONFIRM_SIGN_IN_WITH_TOTP_CODE' } }
const SMS: SignInOutput = { isSignedIn: false, nextStep: { signInStep: 'CONFIRM_SIGN_IN_WITH_SMS_CODE' } }
/** Cognito's MFA_SETUP on a pool that requires MFA (TOTP only): the key, and the URI Amplify builds from it. */
const getSetupUri = vi.fn((appName: string) => new URL(`otpauth://totp/${encodeURIComponent(appName)}:alice?secret=JBSWY3DP&issuer=${encodeURIComponent(appName)}`))
const TOTP_SETUP: SignInOutput = {
  isSignedIn: false,
  nextStep: { signInStep: 'CONTINUE_SIGN_IN_WITH_TOTP_SETUP', totpSetupDetails: { sharedSecret: 'JBSWY3DP', getSetupUri } },
}
const MFA_SETUP_SELECTION: SignInOutput = {
  isSignedIn: false, nextStep: { signInStep: 'CONTINUE_SIGN_IN_WITH_MFA_SETUP_SELECTION', allowedMFATypes: ['TOTP'] },
}

/** The rejection of `promise` (fails the test when it resolves). */
async function rejectionOf(promise: Promise<unknown>): Promise<unknown> {
  try {
    await promise
  } catch (error: unknown) {
    return error
  }
  throw new Error('expected a rejection')
}

beforeEach(() => {
  vi.clearAllMocks()
  cognitoConfig.userPoolId = 'us-east-1_test123'
  amplify.fetchAuthSession.mockResolvedValue(sessionWithTokens())
  amplify.signOut.mockResolvedValue(undefined)
})

describe('isConfigured', () => {
  it('is true with a user pool and client id, false without', () => {
    expect(authService.isConfigured()).toBe(true)
    cognitoConfig.userPoolId = ''
    expect(authService.isConfigured()).toBe(false)
  })
})

describe('signIn', () => {
  it('signs in with Amplify and stores the session tokens and user', async () => {
    amplify.signIn.mockResolvedValue(DONE)

    await authService.signIn('alice', 'password123')

    expect(amplify.signIn).toHaveBeenCalledWith({ username: 'alice', password: 'password123' })
    expect(amplify.fetchAuthSession).toHaveBeenCalledWith({ forceRefresh: false })
    expect(store.setTokens).toHaveBeenCalledWith({ accessToken: ACCESS_TOKEN, idToken: ID_TOKEN })
    expect(store.setUser).toHaveBeenCalledWith({
      username: 'alice', email: 'a@example.com', name: undefined, groups: ['users'], sub: 'sub-123',
    })
  })

  it('configures Amplify before signing in, whatever ran first', async () => {
    amplify.signIn.mockImplementation(() => {
      expect(configureAmplify).toHaveBeenCalledWith()
      return Promise.resolve(DONE)
    })

    await authService.signIn('alice', 'password123')

    expect(amplify.signIn).toHaveBeenCalledTimes(1)
  })

  it('refuses a DONE sign-in that left no tokens, as its own error', async () => {
    amplify.signIn.mockResolvedValue(DONE)
    amplify.fetchAuthSession.mockResolvedValue({ tokens: undefined })

    const error = await rejectionOf(authService.signIn('alice', 'password123'))

    expect(error).toHaveProperty('code', NO_SESSION_AFTER_SIGN_IN)
    expect(store.setTokens).not.toHaveBeenCalled()
  })

  it('rejects with the Cognito error when sign-in fails', async () => {
    const refused = Object.assign(new Error('Incorrect username or password.'), { name: 'NotAuthorizedException' })
    amplify.signIn.mockRejectedValue(refused)

    await expect(authService.signIn('alice', 'wrong')).rejects.toBe(refused)
    expect(store.setTokens).not.toHaveBeenCalled()
  })

  it('rejects with NewPasswordRequired for the first-login challenge, storing nothing', async () => {
    amplify.signIn.mockResolvedValue(NEW_PASSWORD)

    const error = await rejectionOf(authService.signIn('alice', 'temporary'))

    expect(error).toBeInstanceOf(AuthChallengeError)
    expect(isNewPasswordChallenge(error)).toBe(true)
    expect(store.setTokens).not.toHaveBeenCalled()
  })

  it('refuses a step the page does not offer (SMS MFA)', async () => {
    amplify.signIn.mockResolvedValue(SMS)

    const error = await rejectionOf(authService.signIn('alice', 'password123'))

    expect(error).toHaveProperty('code', UNSUPPORTED_SIGN_IN_STEP)
    expect(isNewPasswordChallenge(error)).toBe(false)
    expect(totpChallengeOf(error)).toBeNull()
    expect(store.setTokens).not.toHaveBeenCalled()
  })

  it('asks for the authenticator code when the pool requires MFA, storing nothing', async () => {
    amplify.signIn.mockResolvedValue(TOTP)

    const error = await rejectionOf(authService.signIn('alice', 'password123'))

    expect(totpChallengeOf(error)).toMatchObject({ code: TOTP_CODE_REQUIRED, setup: undefined })
    expect(isNewPasswordChallenge(error)).toBe(false)
    expect(store.setTokens).not.toHaveBeenCalled()
  })

  it('hands over the key and its otpauth URI when the authenticator app must be set up first', async () => {
    amplify.signIn.mockResolvedValue(TOTP_SETUP)

    const error = await rejectionOf(authService.signIn('alice', 'password123'))

    expect(totpChallengeOf(error)).toMatchObject({
      code: TOTP_SETUP_REQUIRED,
      setup: { sharedSecret: 'JBSWY3DP', setupUri: 'otpauth://totp/VoC%20Analytics:alice?secret=JBSWY3DP&issuer=VoC%20Analytics' },
    })
    expect(getSetupUri).toHaveBeenCalledWith(TOTP_ISSUER)
    expect(store.setTokens).not.toHaveBeenCalled()
  })

  it('answers "which MFA to set up" with the authenticator app, then asks for its setup', async () => {
    amplify.signIn.mockResolvedValue(MFA_SETUP_SELECTION)
    amplify.confirmSignIn.mockResolvedValue(TOTP_SETUP)

    const error = await rejectionOf(authService.signIn('alice', 'password123'))

    expect(amplify.confirmSignIn).toHaveBeenCalledWith({ challengeResponse: 'TOTP' })
    expect(error).toHaveProperty('code', TOTP_SETUP_REQUIRED)
  })

  it('refuses an MFA choice without the authenticator app among its types', async () => {
    amplify.signIn.mockResolvedValue({
      isSignedIn: false, nextStep: { signInStep: 'CONTINUE_SIGN_IN_WITH_MFA_SELECTION', allowedMFATypes: ['SMS'] },
    } satisfies SignInOutput)

    const error = await rejectionOf(authService.signIn('alice', 'password123'))

    expect(error).toHaveProperty('code', UNSUPPORTED_SIGN_IN_STEP)
    expect(amplify.confirmSignIn).not.toHaveBeenCalled()
  })

  it('signs a leftover Amplify session out, then signs in once more', async () => {
    const already = Object.assign(new Error('There is already a signed in user.'), { name: 'UserAlreadyAuthenticatedException' })
    amplify.signIn.mockRejectedValueOnce(already).mockResolvedValueOnce(DONE)

    await authService.signIn('alice', 'password123')

    expect(amplify.signOut).toHaveBeenCalledTimes(1)
    expect(amplify.signIn).toHaveBeenCalledTimes(2)
    expect(store.setTokens).toHaveBeenCalledTimes(1)
  })

  it('waits for a sign-out still revoking before it signs in', async () => {
    const order: string[] = []
    amplify.signOut.mockImplementation(async () => { await Promise.resolve(); order.push('signOut') })
    amplify.signIn.mockImplementation(() => { order.push('signIn'); return Promise.resolve(DONE) })

    authService.signOut()
    await authService.signIn('alice', 'password123')

    expect(order).toStrictEqual(['signOut', 'signIn'])
  })

  it('refuses with a ConfigError when Cognito is not configured', async () => {
    cognitoConfig.userPoolId = ''
    await expect(authService.signIn('alice', 'password123')).rejects.toThrow('Cognito not configured')
    expect(amplify.signIn).not.toHaveBeenCalled()
  })
})

describe('signInWithPasskey', () => {
  const passkeyInput = { username: 'alice', options: { authFlowType: 'USER_AUTH', preferredChallenge: 'WEB_AUTHN' } }

  it('signs in through USER_AUTH preferring WEB_AUTHN (username trimmed) and stores the session', async () => {
    amplify.signIn.mockResolvedValue(DONE)
    await authService.signInWithPasskey('  alice ')
    expect(amplify.signIn).toHaveBeenCalledExactlyOnceWith(passkeyInput)
    expect(store.setTokens).toHaveBeenCalledWith({ accessToken: ACCESS_TOKEN, idToken: ID_TOKEN })
  })

  it('is no_passkey when Cognito offers another first factor instead, abandoning that sign-in', async () => {
    amplify.signIn.mockResolvedValue({ isSignedIn: false, nextStep: { signInStep: 'CONTINUE_SIGN_IN_WITH_FIRST_FACTOR_SELECTION', availableChallenges: ['PASSWORD'] } })
    expect(await rejectionOf(authService.signInWithPasskey('alice'))).toHaveProperty('code', 'no_passkey')
    expect([store.setTokens.mock.calls.length, amplify.signOut.mock.calls.length]).toStrictEqual([0, 1])
  })

  it('answers a new-password step as the password sign-in does, not as no_passkey', async () => {
    amplify.signIn.mockResolvedValue(NEW_PASSWORD)
    expect(isNewPasswordChallenge(await rejectionOf(authService.signInWithPasskey('alice')))).toBe(true)
  })

  it.each([
    ['PasskeyAuthenticationCanceled', 'cancelled'],
    ['PasskeyNotSupported', 'unsupported'],
    ['NotAuthorizedException', 'unknown'],
  ])('names Amplify\'s %s as %s', async (name, code) => {
    amplify.signIn.mockRejectedValue(Object.assign(new Error('x'), { name }))
    expect(await rejectionOf(authService.signInWithPasskey('alice'))).toHaveProperty('code', code)
  })

  it('signs a session Amplify still holds out first, then tries once more', async () => {
    amplify.signIn
      .mockRejectedValueOnce(Object.assign(new Error('held'), { name: 'UserAlreadyAuthenticatedException' }))
      .mockResolvedValueOnce(DONE)
    await authService.signInWithPasskey('alice')
    expect([amplify.signOut.mock.calls.length, amplify.signIn.mock.calls.length]).toStrictEqual([1, 2])
  })
})

describe('completeNewPassword', () => {
  it('answers the challenge and stores the session', async () => {
    amplify.confirmSignIn.mockResolvedValue(DONE)

    await authService.completeNewPassword('NewPassword!1')

    expect(amplify.confirmSignIn).toHaveBeenCalledWith({ challengeResponse: 'NewPassword!1' })
    expect(store.setTokens).toHaveBeenCalledWith({ accessToken: ACCESS_TOKEN, idToken: ID_TOKEN })
  })
})

describe('confirmTotpCode', () => {
  it('answers the challenge with the code, spaces dropped, and stores the session', async () => {
    amplify.confirmSignIn.mockResolvedValue(DONE)

    await authService.confirmTotpCode(' 123 456 ')

    expect(amplify.confirmSignIn).toHaveBeenCalledWith({ challengeResponse: '123456' })
    expect(store.setTokens).toHaveBeenCalledWith({ accessToken: ACCESS_TOKEN, idToken: ID_TOKEN })
  })

  it('asks for a code again when Cognito wants one after the setup', async () => {
    amplify.confirmSignIn.mockResolvedValue(TOTP)

    const error = await rejectionOf(authService.confirmTotpCode('123456'))

    expect(error).toHaveProperty('code', TOTP_CODE_REQUIRED)
    expect(store.setTokens).not.toHaveBeenCalled()
  })

  it('rejects with the Cognito error for a refused code', async () => {
    const refused = Object.assign(new Error('Invalid code received for user'), { name: 'CodeMismatchException' })
    amplify.confirmSignIn.mockRejectedValue(refused)

    await expect(authService.confirmTotpCode('000000')).rejects.toBe(refused)
  })
})

describe('completeNewPassword then the authenticator', () => {
  it('asks for the authenticator setup after the first-login password', async () => {
    amplify.confirmSignIn.mockResolvedValue(TOTP_SETUP)

    const error = await rejectionOf(authService.completeNewPassword('N3w-password!'))

    expect(error).toHaveProperty('code', TOTP_SETUP_REQUIRED)
  })
})

describe('refreshSession', () => {
  it('forces a refresh and stores the new tokens', async () => {
    await authService.refreshSession()

    expect(amplify.fetchAuthSession).toHaveBeenCalledWith({ forceRefresh: true })
    expect(store.setTokens).toHaveBeenCalledWith({ accessToken: ACCESS_TOKEN, idToken: ID_TOKEN })
    expect(store.logout).not.toHaveBeenCalled()
  })

  it('signs out and rejects when there is no session to refresh', async () => {
    amplify.fetchAuthSession.mockResolvedValue({ tokens: undefined })

    await expect(authService.refreshSession()).rejects.toThrow('please sign in again')
    expect(store.logout).toHaveBeenCalledTimes(1)
  })

  it('signs out and rejects when the refresh fails', async () => {
    amplify.fetchAuthSession.mockRejectedValue(new Error('Network error'))

    await expect(authService.refreshSession()).rejects.toThrow('Network error')
    expect(store.logout).toHaveBeenCalledTimes(1)
    expect(store.setTokens).not.toHaveBeenCalled()
  })
})

describe('signOut', () => {
  it('clears authStore at once and signs Amplify out behind it', async () => {
    authService.signOut()

    expect(store.logout).toHaveBeenCalledTimes(1)
    await vi.waitFor(() => expect(amplify.signOut).toHaveBeenCalledWith())
  })

  it('swallows a failed revoke (the local tokens are cleared regardless)', async () => {
    amplify.signOut.mockRejectedValue(new Error('offline'))
    authService.signOut()
    amplify.signIn.mockResolvedValue(DONE)

    await expect(authService.signIn('alice', 'password123')).resolves.toBeUndefined()
  })
})

describe('getIdToken', () => {
  it('reads the ID token from authStore', () => {
    expect(authService.getIdToken()).toBe('stored-id')
  })
})

describe('password reset and change', () => {
  it('forgotPassword emails a reset code', async () => {
    amplify.resetPassword.mockResolvedValue({})
    await authService.forgotPassword('alice')
    expect(amplify.resetPassword).toHaveBeenCalledWith({ username: 'alice' })
  })

  it('confirmPassword sets the new password with the code', async () => {
    amplify.confirmResetPassword.mockResolvedValue(undefined)
    await authService.confirmPassword('alice', '123456', 'NewPassword!1')
    expect(amplify.confirmResetPassword).toHaveBeenCalledWith({
      username: 'alice', confirmationCode: '123456', newPassword: 'NewPassword!1',
    })
  })

  it('changePassword passes the Cognito refusal through (the page words "Incorrect")', async () => {
    const refused = new Error('Incorrect username or password.')
    amplify.updatePassword.mockRejectedValue(refused)

    await expect(authService.changePassword('old', 'NewPassword!1')).rejects.toBe(refused)
    expect(amplify.updatePassword).toHaveBeenCalledWith({ oldPassword: 'old', newPassword: 'NewPassword!1' })
  })
})
