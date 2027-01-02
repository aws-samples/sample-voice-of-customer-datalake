/**
 * The Login page on a deployment that requires MFA (`-c requireMfa=true`): a person with no authenticator app yet
 * (an existing user's first sign-in after the switch included) is shown the QR code and the key, then signs in with
 * the app's first code; later sign-ins ask for the code alone. Nobody is left without a way in: a refused code keeps
 * the step, and "Back to login" starts again.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '../../test/query-client'
import { TestRouter } from '../../test/TestRouter'

const mockSignIn = vi.fn<(username: string, password: string) => Promise<void>>()
const mockCompleteNewPassword = vi.fn<(password: string) => Promise<void>>()
const mockConfirmTotpCode = vi.fn<(code: string) => Promise<void>>()

vi.mock('../../services/auth', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../services/auth')>(),
  authService: {
    signIn: (username: string, password: string) => mockSignIn(username, password),
    completeNewPassword: (password: string) => mockCompleteNewPassword(password),
    confirmTotpCode: (code: string) => mockConfirmTotpCode(code),
  },
}))

const mockNavigate = vi.fn()
vi.mock('react-router-dom', async () => ({
  ...await vi.importActual('react-router-dom'),
  useNavigate: () => mockNavigate,
  useLocation: () => ({ state: { from: '/dashboard' }, search: '' }),
}))

import Login from './Login'
import { AuthChallengeError, NEW_PASSWORD_REQUIRED, TotpChallengeError } from '../../services/auth'

const SETUP = new TotpChallengeError({
  sharedSecret: 'JBSWY3DPEHPK3PXP',
  setupUri: 'otpauth://totp/VoC%20Analytics:dana?secret=JBSWY3DPEHPK3PXP&issuer=VoC%20Analytics',
})
const CODE = new TotpChallengeError()
const CODE_FIELD = { name: '6-digit code' }

/** Render the page and sign in as dana with a password. */
async function signIn() {
  const user = userEvent.setup()
  renderWithQueryClient(<TestRouter initialEntries={['/login']}><Login /></TestRouter>)
  await user.type(screen.getByPlaceholderText(/Enter your username/i), 'dana')
  await user.type(screen.getByPlaceholderText(/Enter your password/i), 'a-password')
  await user.click(screen.getByRole('button', { name: /sign in/i }))
  return user
}

beforeEach(() => {
  vi.clearAllMocks()
  mockConfirmTotpCode.mockResolvedValue(undefined)
})

describe('Login with required MFA', () => {
  it('shows the authenticator setup with its QR code and grouped key', async () => {
    mockSignIn.mockRejectedValue(SETUP)
    await signIn()

    expect(await screen.findByRole('heading', { name: 'Set up your authenticator app' })).toBeVisible()
    expect(screen.getByTitle('QR code that adds this account to an authenticator app')).toBeInTheDocument()
    expect(screen.getByText('JBSW Y3DP EHPK 3PXP')).toBeVisible()
  })

  it('signs in with the first code typed at the authenticator setup, spaces dropped', async () => {
    mockSignIn.mockRejectedValue(SETUP)
    const user = await signIn()
    await user.type(await screen.findByRole('textbox', CODE_FIELD), '123 456')
    await user.click(screen.getByRole('button', { name: 'Verify' }))

    expect(mockConfirmTotpCode).toHaveBeenCalledExactlyOnceWith('123456')
    expect(mockNavigate).toHaveBeenCalledWith('/dashboard', { replace: true })
  })

  it('asks for the code alone once the app is set up, naming the issuer', async () => {
    mockSignIn.mockRejectedValue(CODE)
    await signIn()

    expect(await screen.findByRole('heading', { name: 'Enter your sign-in code' })).toBeVisible()
    expect(screen.getByText(/the 6-digit code it shows for VoC Analytics/)).toBeVisible()
    expect(screen.queryByText('Setup key')).toBeNull()
  })

  it('moves from the setup to a fresh code step when Cognito asks for a code again', async () => {
    mockSignIn.mockRejectedValue(SETUP)
    mockConfirmTotpCode.mockRejectedValueOnce(CODE)
    const user = await signIn()
    await user.type(await screen.findByRole('textbox', CODE_FIELD), '123456')
    await user.click(screen.getByRole('button', { name: 'Verify' }))

    expect(await screen.findByRole('heading', { name: 'Enter your sign-in code' })).toBeVisible()
    expect(screen.getByRole('textbox', CODE_FIELD)).toHaveValue('')
    expect(mockNavigate).not.toHaveBeenCalled()
  })

  it('refuses anything but six digits before asking Cognito', async () => {
    mockSignIn.mockRejectedValue(CODE)
    const user = await signIn()
    await user.type(await screen.findByRole('textbox', CODE_FIELD), '12345')
    await user.click(screen.getByRole('button', { name: 'Verify' }))

    expect(screen.getByRole('alert')).toHaveTextContent('Enter the 6 digits your authenticator app shows.')
    expect(mockConfirmTotpCode).not.toHaveBeenCalled()
  })

  it('keeps the step after a refused code, and Back to login starts again', async () => {
    mockSignIn.mockRejectedValue(CODE)
    mockConfirmTotpCode.mockRejectedValue(Object.assign(new Error('Invalid code received for user'), { name: 'CodeMismatchException' }))
    const user = await signIn()
    await user.type(await screen.findByRole('textbox', CODE_FIELD), '000000')
    await user.click(screen.getByRole('button', { name: 'Verify' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(/That code did not work/)
    expect(screen.getByRole('heading', { name: 'Enter your sign-in code' })).toBeVisible()
    await user.click(screen.getByRole('button', { name: 'Back to login' }))
    expect(screen.getByRole('button', { name: /sign in/i })).toBeVisible()
    expect(mockNavigate).not.toHaveBeenCalled()
  })

  it('takes the first-login password first, then the authenticator setup', async () => {
    mockSignIn.mockRejectedValue(new AuthChallengeError(NEW_PASSWORD_REQUIRED, 'New password required'))
    mockCompleteNewPassword.mockRejectedValue(SETUP)
    const user = await signIn()
    await user.type(await screen.findByPlaceholderText('Enter new password'), 'N3w-password!-long')
    await user.type(screen.getByPlaceholderText('Confirm new password'), 'N3w-password!-long')
    await user.click(screen.getByRole('button', { name: 'Set Password' }))

    expect(await screen.findByRole('heading', { name: 'Set up your authenticator app' })).toBeVisible()
  })
})
