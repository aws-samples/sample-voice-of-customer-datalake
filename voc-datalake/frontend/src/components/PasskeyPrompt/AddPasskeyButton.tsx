import { KeyRound } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import PendingButton from '../PendingButton/PendingButton'

/** "Add a passkey", with a spinner while the browser and Cognito register it. */
export default function AddPasskeyButton({ pending, onAdd }: Readonly<{ pending: boolean; onAdd: () => void }>) {
  const { t } = useTranslation('login')
  return (
    <PendingButton type="button" className="btn btn-primary" disabled={pending} pending={pending} icon={KeyRound} iconSize={16} onClick={onAdd}>
      {t('passkey.add')}
    </PendingButton>
  )
}
