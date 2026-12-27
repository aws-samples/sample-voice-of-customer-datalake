/**
 * @fileoverview "Promote to company" on a project persona (admins, 5.60): copies the
 * persona into the company library (Knowledge → Company → Personas). The copy is
 * independent and starts without research notes; the project keeps its own. Offered in the persona
 * header's ⋯ menu (PersonaHeaderActions); this module says what the last promote did.
 *
 * @module pages/ProjectDetail/PromotePersonaButton
 */
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { COMPANY_PERSONAS_PATH, usePromotePersona } from './usePromotePersona'
import { serverReason } from '../../lib/errors'

type PromoteMutation = ReturnType<typeof usePromotePersona>

/** What the last promote did: a link to the library, or why it failed. */
export function PromoteStatus({ promote }: Readonly<{ promote: PromoteMutation }>) {
  const { t } = useTranslation('projectDetail')
  if (promote.isSuccess) {
    return (
      <p role="status" className="mt-3 text-[12px] text-ok">
        {t('personas.promote.done')}{' '}
        <Link to={COMPANY_PERSONAS_PATH} className="link">{t('personas.promote.openLibrary')}</Link>
      </p>
    )
  }
  if (promote.isError) {
    return <p role="alert" className="mt-3 text-[12px] text-danger">{serverReason(promote.error) ?? t('personas.promote.failed')}</p>
  }
  return null
}
