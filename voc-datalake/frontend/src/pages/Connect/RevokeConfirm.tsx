/**
 * @fileoverview The "Revoke …?" confirmation shared by "My tokens" and "My sign-ins": a danger
 * ConfirmModal, open while an item is pending, whose confirm revokes it.
 *
 * @module pages/Connect/RevokeConfirm
 */
import { useTranslation } from 'react-i18next'
import ConfirmModal from '../../components/ConfirmModal/ConfirmModal'

export function RevokeConfirm<T>({ pending, title, message, isLoading, onConfirm, onCancel }: Readonly<{
  /** The item to revoke; null: closed. */
  pending: T | null
  title: string
  message: string
  isLoading: boolean
  onConfirm: (item: T) => void
  onCancel: () => void
}>) {
  const { t } = useTranslation('common')
  return (
    <ConfirmModal
      isOpen={pending !== null}
      title={title}
      message={message}
      confirmLabel={t('connect.revoke')}
      variant="danger"
      isLoading={isLoading}
      onConfirm={() => { if (pending !== null) onConfirm(pending) }}
      onCancel={onCancel}
    />
  )
}
