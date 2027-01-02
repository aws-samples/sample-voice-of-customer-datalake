/**
 * @fileoverview Login page with AWS Cognito authentication.
 *
 * Features:
 * - Username/password authentication
 * - New password challenge handling (first login)
 * - Authenticator-app setup and codes, where the deployment requires MFA (TotpForm)
 * - Forgot password flow with verification code
 * - Redirect to original destination after login
 *
 * @module pages/Login
 */

import {
  useState, type SyntheticEvent,
} from 'react'
import { useTranslation } from 'react-i18next'
import {
  useNavigate, useLocation,
} from 'react-router-dom'
import ThemeMark from '../../components/ThemeMark/ThemeMark'
import {
  AuthChallengeError, authService, isNewPasswordChallenge, totpChallengeOf, type TotpChallengeError,
} from '../../services/auth'
import { canUsePasskeys, passkeyAuth } from '../../services/passkeyAuth'
import { passkeyErrorText } from '../../components/PasskeyPrompt/passkeyErrorText'
import { isSessionExpiredRedirect } from '../../services/sessionExpiry'
import { newPasswordProblem } from '../../services/passwordPolicy'
import { checkedSubmit } from '../../utils/checkedSubmit'
import { LANDING_STATE } from '../../utils/landing'
import {
  LoginForm,
  NewPasswordForm,
  ForgotPasswordForm,
  ConfirmPasswordForm,
  type LoginFormProps,
} from './LoginForms'
import { TotpForm } from './TotpForm'

type AuthMode = 'login' | 'newPassword' | 'forgotPassword' | 'confirmPassword'

interface CognitoError {
  message?: string
}

function isCognitoError(err: unknown): err is CognitoError {
  return typeof err === 'object' && err !== null
}

function getFromPath(state: unknown): string {
  if (state != null && typeof state === 'object' && 'from' in state) {
    const fromValue = state.from
    if (typeof fromValue === 'string') return fromValue
  }
  return '/'
}

/** Cognito's own message when it gave one; the translated fallback otherwise. */
function extractErrorMessage(err: unknown, fallback: string): string {
  // The service's own sign-in errors (an unsupported step, no session) carry developer English.
  if (err instanceof AuthChallengeError) return fallback
  if (isCognitoError(err) && err.message != null && err.message !== '') {
    return err.message
  }
  return fallback
}

// Auth Form Content - renders the appropriate form based on mode.
// The login-form slice of these props is the LoginForm contract itself, minus
// the two callbacks this component rewires (`onSubmit`, `onForgotPassword`).
interface AuthFormContentProps extends Omit<LoginFormProps, 'onSubmit' | 'onForgotPassword'> {
  readonly mode: AuthMode
  readonly newPassword: string
  readonly confirmNewPassword: string
  readonly verificationCode: string
  readonly onNewPasswordChange: (value: string) => void
  readonly onConfirmPasswordChange: (value: string) => void
  readonly onVerificationCodeChange: (value: string) => void
  readonly onSetShowPassword: (checked: boolean) => void
  readonly onLogin: (e: SyntheticEvent) => void
  readonly onNewPassword: (e: SyntheticEvent) => void
  readonly onForgotPassword: (e: SyntheticEvent) => void
  readonly onConfirmPassword: (e: SyntheticEvent) => void
  readonly onSwitchToForgotPassword: () => void
  readonly onBackToLogin: () => void
}

function AuthFormContent({
  mode,
  username,
  password,
  newPassword,
  confirmNewPassword,
  verificationCode,
  showPassword,
  isLoading,
  error,
  message,
  onUsernameChange,
  onPasswordChange,
  onNewPasswordChange,
  onConfirmPasswordChange,
  onVerificationCodeChange,
  onToggleShowPassword,
  onSetShowPassword,
  onLogin,
  onNewPassword,
  onForgotPassword,
  onConfirmPassword,
  onSwitchToForgotPassword,
  onBackToLogin,
  onPasskeySignIn,
}: Readonly<AuthFormContentProps>) {
  if (mode === 'login') {
    return (
      <LoginForm
        username={username}
        password={password}
        showPassword={showPassword}
        isLoading={isLoading}
        error={error}
        message={message}
        onUsernameChange={onUsernameChange}
        onPasswordChange={onPasswordChange}
        onToggleShowPassword={onToggleShowPassword}
        onSubmit={onLogin}
        onForgotPassword={onSwitchToForgotPassword}
        onPasskeySignIn={onPasskeySignIn}
      />
    )
  }

  if (mode === 'newPassword') {
    return (
      <NewPasswordForm
        newPassword={newPassword}
        confirmNewPassword={confirmNewPassword}
        showPassword={showPassword}
        isLoading={isLoading}
        error={error}
        onNewPasswordChange={onNewPasswordChange}
        onConfirmPasswordChange={onConfirmPasswordChange}
        onToggleShowPassword={onSetShowPassword}
        onSubmit={onNewPassword}
      />
    )
  }

  if (mode === 'forgotPassword') {
    return (
      <ForgotPasswordForm
        username={username}
        isLoading={isLoading}
        error={error}
        onUsernameChange={onUsernameChange}
        onSubmit={onForgotPassword}
        onBackToLogin={onBackToLogin}
      />
    )
  }

  return (
    <ConfirmPasswordForm
      verificationCode={verificationCode}
      newPassword={newPassword}
      confirmNewPassword={confirmNewPassword}
      showPassword={showPassword}
      isLoading={isLoading}
      error={error}
      onVerificationCodeChange={onVerificationCodeChange}
      onNewPasswordChange={onNewPasswordChange}
      onConfirmPasswordChange={onConfirmPasswordChange}
      onSubmit={onConfirmPassword}
      onBackToLogin={onBackToLogin}
    />
  )
}

// Main Login Component
export default function Login() {
  const { t } = useTranslation('login')
  const navigate = useNavigate()
  const location = useLocation()
  const from = getFromPath(location.state)
  // Signing in to "/" is a landing: Home then honours the user's start page (utils/landing).
  const continueAfterSignIn = () => void navigate(from, from === '/' ? { replace: true, state: LANDING_STATE } : { replace: true })
  const [mode, setMode] = useState<AuthMode>('login')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmNewPassword, setConfirmNewPassword] = useState('')
  const [verificationCode, setVerificationCode] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  /** A sign-in waiting for its new password (Amplify keeps the challenge itself). */
  const [challengePending, setChallengePending] = useState(false)
  /** A sign-in waiting for an authenticator-app code (and its setup first, when `setup` is set). */
  const [totp, setTotp] = useState<TotpChallengeError | null>(null)

  /*
   * Arriving here because a session died is not the same as arriving here to
   * sign in, and the user is owed the difference — otherwise an app that was
   * working a moment ago just becomes a login form. Derived per render rather
   * than seeded into state so it survives translations loading late, and a
   * real submit error (wrong password) takes precedence over it.
   */
  const expiredNotice = isSessionExpiredRedirect(location.pathname)
    ? t('errors.sessionExpired')
    : null

  /** Moves to the form a sign-in challenge needs; false when `err` is none (a refusal to show). */
  const followChallenge = (err: unknown): boolean => {
    const totpStep = totpChallengeOf(err)
    if (totpStep !== null) {
      setTotp(totpStep)
    } else if (isNewPasswordChallenge(err)) {
      setChallengePending(true)
      setMode('newPassword')
    } else {
      return false
    }
    setError(null)
    return true
  }

  const handleLogin = async (e: SyntheticEvent) => {
    e.preventDefault()
    setError(null)
    await checkedSubmit({
      problem: null, setError, setBusy: setIsLoading,
      send: async () => {
        await authService.signIn(username, password)
        continueAfterSignIn()
      },
      failure: (err) => (followChallenge(err) ? null : extractErrorMessage(err, t('errors.loginFailed'))),
    })
  }

  /** Why a new password and its confirmation may not go to Cognito yet (it enforces the policy too), or null. */
  const newPasswordError = (): string | null => {
    const problem = newPasswordProblem(newPassword, confirmNewPassword)
    if (problem === null) return null
    return problem === 'mismatch' ? t('errors.passwordsDoNotMatch') : t('errors.passwordTooShort')
  }

  const handleNewPassword = async (e: SyntheticEvent) => {
    e.preventDefault()
    setError(null)
    const invalid = newPasswordError()
    if (invalid === null && !challengePending) {
      setError(t('errors.sessionExpired'))
      setMode('login')
      return
    }
    await checkedSubmit({
      problem: invalid, setError, setBusy: setIsLoading,
      send: async () => {
        await authService.completeNewPassword(newPassword)
        continueAfterSignIn()
      },
      // With MFA required, the authenticator app's setup follows the first-login password.
      failure: (err) => (followChallenge(err) ? null : extractErrorMessage(err, t('errors.failedNewPassword'))),
    })
  }

  const handleForgotPassword = async (e: SyntheticEvent) => {
    e.preventDefault()
    setError(null)
    setMessage(null)
    await checkedSubmit({
      problem: null, setError, setBusy: setIsLoading,
      send: async () => {
        await authService.forgotPassword(username)
        setMessage(t('errors.verificationCodeSent'))
        setMode('confirmPassword')
      },
      failure: (err) => extractErrorMessage(err, t('errors.failedSendCode')),
    })
  }

  const handleConfirmPassword = async (e: SyntheticEvent) => {
    e.preventDefault()
    setError(null)
    await checkedSubmit({
      problem: newPasswordError(), setError, setBusy: setIsLoading,
      send: async () => {
        await authService.confirmPassword(username, verificationCode, newPassword)
        setMessage(t('errors.passwordResetSuccess'))
        setMode('login')
        setPassword('')
        setNewPassword('')
        setConfirmNewPassword('')
        setVerificationCode('')
      },
      failure: (err) => extractErrorMessage(err, t('errors.failedResetPassword')),
    })
  }

  const handlePasskeySignIn = async () => {
    setError(null)
    setMessage(null)
    if (username.trim() === '') {
      setError(t('login:passkey.errors.needUsername'))
      return
    }
    setIsLoading(true)
    try {
      await passkeyAuth.signIn(username)
      continueAfterSignIn()
    } catch (err: unknown) {
      // A first-login account must still set its password: the same form as after a password sign-in.
      if (!followChallenge(err)) setError(passkeyErrorText(t, err))
    } finally {
      setIsLoading(false)
    }
  }

  const handleSwitchToForgotPassword = () => {
    setMode('forgotPassword')
    setError(null)
    setMessage(null)
  }

  const handleBackToLogin = () => {
    setTotp(null)
    setMode('login')
    setError(null)
  }

  const handleToggleShowPassword = () => {
    setShowPassword((prev) => !prev)
  }

  return (
    <main className="min-h-screen bg-bg flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="flex justify-center mb-4">
            <ThemeMark className="w-12 h-12 text-accent-text" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-text-strong">{t('appName', { ns: 'common' })}</h1>
          <p className="text-muted mt-1">{t('appTagline', { ns: 'common' })}</p>
        </div>

        <div className="bg-card border border-border rounded-xl shadow-2xl p-8">
          {totp === null ? (
            <AuthFormContent
              mode={mode}
              username={username}
              password={password}
              newPassword={newPassword}
              confirmNewPassword={confirmNewPassword}
              verificationCode={verificationCode}
              showPassword={showPassword}
              isLoading={isLoading}
              error={error ?? expiredNotice}
              message={message}
              onUsernameChange={setUsername}
              onPasswordChange={setPassword}
              onNewPasswordChange={setNewPassword}
              onConfirmPasswordChange={setConfirmNewPassword}
              onVerificationCodeChange={setVerificationCode}
              onToggleShowPassword={handleToggleShowPassword}
              onSetShowPassword={setShowPassword}
              onLogin={(e) => void handleLogin(e)}
              onNewPassword={(e) => void handleNewPassword(e)}
              onForgotPassword={(e) => void handleForgotPassword(e)}
              onConfirmPassword={(e) => void handleConfirmPassword(e)}
              onSwitchToForgotPassword={handleSwitchToForgotPassword}
              onBackToLogin={handleBackToLogin}
              onPasskeySignIn={canUsePasskeys() ? () => void handlePasskeySignIn() : undefined}
            />
          ) : (
            // Keyed by its step, so the code field starts empty when the setup hands over to a code.
            <TotpForm
              key={totp.code}
              challenge={totp}
              onSignedIn={continueAfterSignIn}
              onNextChallenge={setTotp}
              onBackToLogin={handleBackToLogin}
            />
          )}
        </div>

        <p className="text-center text-muted text-sm mt-6">
          {t('contactAdmin')}
        </p>
      </div>
    </main>
  )
}
