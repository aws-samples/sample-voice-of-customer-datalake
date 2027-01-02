/**
 * @fileoverview A persona's protection (ported from #429 by @aws-bryan): a protected persona
 * is kept when the project's personas are replaced by a new generation. Editors toggle it from the
 * header's ⋯ menu (PersonaHeaderActions); everyone sees the "Protected" badge.
 *
 * @module pages/ProjectDetail/PersonaProtectToggle
 */
import { Lock } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import type { PersonaProtection } from './usePersonaProtection'
import { IconBadge } from '../../components/IconBadge/IconBadge'

interface PersonaProtectToggleProps {
  readonly personaId: string
  readonly isProtected: boolean
  readonly protection: PersonaProtection
}

/** The badge under the persona's name, and the failed save, announced. */
export function PersonaProtectStatus({ personaId, isProtected, protection }: PersonaProtectToggleProps) {
  const { t } = useTranslation('projectDetail')
  return (
    <>
      {isProtected ? (
        <IconBadge toneClass="badge-muted" icon={Lock} className="mt-1.5" title={t('personas.protectedHint')}>
          {t('personas.protected')}
        </IconBadge>
      ) : null}
      {protection.failedFor(personaId) ? (
        <p role="alert" className="mt-1.5 text-[12px] text-danger">{t('personas.protectFailed')}</p>
      ) : null}
    </>
  )
}
