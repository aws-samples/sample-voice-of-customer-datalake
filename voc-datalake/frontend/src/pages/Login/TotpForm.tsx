/**
 * @fileoverview The sign-in steps of a deployment that requires MFA (`-c requireMfa=true`): set up an authenticator
 * app (its QR code and key, then its first code), and the app's code at every sign-in after that.
 * @module pages/Login/TotpForm
 */

import { QRCodeSVG } from 'qrcode.react'
import { useState, type SyntheticEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { QR_ERROR_CORRECTION, QR_MARGIN_MODULES } from '../../components/FormQrCode/qrSymbol'
import {
  authService, totpChallengeOf, TOTP_ISSUER, type TotpChallengeError, type TotpSetup,
} from '../../services/auth'
import { AuthFormFrame, BackToLoginButton } from './LoginForms'
import { TextField } from './LoginSharedComponents'

/** An authenticator app's code: six digits (RFC 6238's usual length, the one Cognito issues). */
const TOTP_CODE = /^\d{6}$/

/** Edge of the setup QR code in CSS pixels: scanned from a phone held at the screen. */
const SETUP_QR_PX = 192

/** The key split in groups of four, as authenticator apps print it, so it can be typed by hand. */
function groupedKey(secret: string): string {
  return secret.match(/.{1,4}/g)?.join(' ') ?? secret
}

/** The QR code and the key the person adds to their authenticator app. */
function TotpSetupKey({ setup }: Readonly<{ setup: TotpSetup }>) {
  const { t } = useTranslation('login')
  return (
    <div className="flex flex-col items-center gap-3">
      <p className="text-sm text-text">{t('totp.setup.scan')}</p>
      <QRCodeSVG
        value={setup.setupUri}
        size={SETUP_QR_PX}
        level={QR_ERROR_CORRECTION}
        marginSize={QR_MARGIN_MODULES}
        title={t('totp.setup.qrTitle')}
        className="bg-white rounded-md"
      />
      <div className="w-full">
        <p className="text-sm font-medium text-text mb-1">{t('totp.setup.keyLabel')}</p>
        <code className="block w-full break-all select-all rounded-md border border-border bg-bg-hover p-2 font-mono text-sm text-text-strong">
          {groupedKey(setup.sharedSecret)}
        </code>
      </div>
    </div>
  )
}

export interface TotpFormProps {
  /** The challenge the sign-in threw: with `setup`, the app must be added first. */
  readonly challenge: TotpChallengeError
  /** Called once the code signed the person in. */
  readonly onSignedIn: () => void
  /** Called when Cognito asks for a code again (after the setup). */
  readonly onNextChallenge: (challenge: TotpChallengeError) => void
  readonly onBackToLogin: () => void
}

/** One authenticator-app step: its setup (QR code, key, first code) or its code at sign-in. */
export function TotpForm({ challenge, onSignedIn, onNextChallenge, onBackToLogin }: Readonly<TotpFormProps>) {
  const { t } = useTranslation('login')
  const [code, setCode] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const { setup } = challenge

  const submit = async (e: SyntheticEvent) => {
    e.preventDefault()
    setError(null)
    const typed = code.replace(/\s/g, '')
    if (!TOTP_CODE.test(typed)) {
      setError(t('totp.errors.codeFormat'))
      return
    }
    setIsLoading(true)
    try {
      await authService.confirmTotpCode(typed)
      onSignedIn()
    } catch (err: unknown) {
      const next = totpChallengeOf(err)
      if (next === null) setError(t('totp.errors.codeRejected'))
      else onNextChallenge(next)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <AuthFormFrame
      title={setup === undefined ? t('totp.code.title') : t('totp.setup.title')}
      description={setup === undefined
        ? t('totp.code.description', { issuer: TOTP_ISSUER })
        : t('totp.setup.description', { issuer: TOTP_ISSUER })}
      error={error}
      submit={{ isLoading, loadingText: t('totp.verifying'), text: t('totp.submit') }}
      onSubmit={(e) => void submit(e)}
      footer={<BackToLoginButton onClick={onBackToLogin} />}
    >
      {setup === undefined ? null : <TotpSetupKey setup={setup} />}
      <TextField
        label={t('totp.codeLabel')}
        value={code}
        onChange={setCode}
        placeholder={t('totp.codePlaceholder')}
        autoComplete="one-time-code"
      />
    </AuthFormFrame>
  )
}
