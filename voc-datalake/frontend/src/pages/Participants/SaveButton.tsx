/**
 * @fileoverview The participants forms' submit button: "Save", with a spinner while the save is in flight.
 * @module pages/Participants/SaveButton
 */
import { useTranslation } from 'react-i18next'
import { Save } from 'lucide-react'
import PendingButton from '../../components/PendingButton/PendingButton'

export default function SaveButton({ pending, disabled, className }: Readonly<{
  /** The save is in flight: the spinner replaces the icon. */
  pending: boolean
  disabled: boolean
  className: string
}>) {
  const { t } = useTranslation('participants')
  return <PendingButton type="submit" className={className} disabled={disabled} pending={pending} icon={Save}>{t('actions.save')}</PendingButton>
}
