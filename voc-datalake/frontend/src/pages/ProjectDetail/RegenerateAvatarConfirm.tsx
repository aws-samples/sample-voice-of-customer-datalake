/**
 * @fileoverview A new avatar is an AI image generation, so it is asked first, never one click: the confirmation the
 * persona header's menu and the "couldn't be made" note's Regenerate both open.
 *
 * @module pages/ProjectDetail/RegenerateAvatarConfirm
 */
import { useTranslation } from 'react-i18next'
import ConfirmModal from '../../components/ConfirmModal/ConfirmModal'

export default function RegenerateAvatarConfirm({ isOpen, onClose, onConfirm }: Readonly<{
  isOpen: boolean
  onClose: () => void
  onConfirm: () => void
}>) {
  const { t } = useTranslation('projectDetail')
  return (
    <ConfirmModal
      isOpen={isOpen}
      variant="info"
      title={t('personas.regenerateAvatarConfirmTitle')}
      message={t('personas.regenerateAvatarConfirmMessage')}
      confirmLabel={t('personas.regenerateAvatar')}
      onConfirm={() => { onClose(); onConfirm() }}
      onCancel={onClose}
    />
  )
}
