/**
 * @fileoverview Account → Preferences → "Agent decisions by email" (8.00.00, G258): the person's own choice of an
 * email when an agent run stops and waits for a decision they see on Home (`/settings/my-decision-email`,
 * api/decisionEmailApi.ts). Off by default; the current workspace's choice inside a workspace, the deployment's
 * outside one. The copy names that scope and who gets the email there: the workspace's admins inside one, the
 * deployment's administrators outside (lambda/agents/decision_mail/recipients.py).
 *
 * Shown only where the deployment sends email (`available`, the server's `-c emailFrom`): elsewhere the card is not
 * rendered at all. A save sends the language the app is in, so the email is written in it.
 *
 * @module pages/Account/DecisionEmailSection
 */
import { useId } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Mail } from 'lucide-react'
import Switch from '../../components/Switch/Switch'
import {
  DEFAULT_DECISION_EMAIL, decisionEmailApi, decisionEmailChanges, decisionEmailKey,
} from '../../api/decisionEmailApi'
import { useCurrentWorkspace } from '../../workspace/currentWorkspace'
import { Section } from './ProfileSections'

export default function DecisionEmailSection() {
  const { t, i18n } = useTranslation('common')
  const hintId = useId()
  const workspace = useCurrentWorkspace()
  const queryKey = decisionEmailKey(workspace?.id ?? '')
  const queryClient = useQueryClient()
  const { data } = useQuery({ queryKey, queryFn: decisionEmailApi.get, retry: 1 })
  const mutation = useMutation({
    mutationFn: decisionEmailApi.save,
    onSuccess: (fresh) => { queryClient.setQueryData(queryKey, fresh) },
  })
  const setting = data ?? DEFAULT_DECISION_EMAIL
  if (!setting.available) return null
  const hint = workspace === null
    ? t('account.decisionEmail.hintDeployment')
    : t('account.decisionEmail.hintWorkspace', { workspace: workspace.name })
  const who = workspace === null ? t('account.decisionEmail.whoDeployment') : t('account.decisionEmail.whoWorkspace')
  return (
    <Section icon={Mail} title={t('account.decisionEmail.title')} description={hint}>
      <div className="space-y-1">
        <Switch label={t('account.decisionEmail.label')} checked={setting.enabled} disabled={mutation.isPending}
          describedBy={hintId} onChange={(enabled) => { mutation.mutate(decisionEmailChanges(enabled, i18n.language)) }} />
        <p id={hintId} className="text-xs text-muted">{who}</p>
      </div>
      {mutation.isError && <p role="alert" className="text-sm text-danger">{t('account.decisionEmail.saveFailed')}</p>}
    </Section>
  )
}
