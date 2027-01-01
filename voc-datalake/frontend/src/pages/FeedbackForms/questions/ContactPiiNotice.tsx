/**
 * @fileoverview The contact question's notice (7.122.00): while the forms source (`feedback_form`) redacts in this
 * scope (its own profile's policy, else the scope's default: lambda/api/feedback_form_handler.py drops the contact
 * names and the policy replaces emails and phone numbers), the contact answers are not kept as typed; under
 * `summary_only` they are not kept at all (the item keeps its summary only). The notice says so and links to the
 * source's policy (Administration → Privacy & access → Source policies, or this workspace's own).
 *
 * It reads `feedback_form_pii`, which the server computes and answers every reader (not only the scope's editors),
 * so everyone who builds a form sees it. An answer without it (a stored default nobody can read) shows no notice.
 *
 * @module pages/FeedbackForms/questions/ContactPiiNotice
 */
import { useTranslation } from 'react-i18next'
import { ShieldAlert } from 'lucide-react'
import Notice from '../../../components/Notice/Notice'
import { useSourceSettings } from '../../../hooks/useDimensions'
import { adminPath } from '../../Settings/adminPaths'
import { WORKSPACE_SETTINGS_PATH } from '../../WorkspaceSettings/workspaceSettingsPaths'
import { useCurrentWorkspace } from '../../../workspace/currentWorkspace'
import type { ContactQuestion } from '../model/formsV2'

/** Whether the question asks for a field a redacting policy changes (the company is kept). */
function asksPersonalData(question: ContactQuestion): boolean {
  return question.fields.name.show || question.fields.email.show || question.fields.phone.show
}

export default function ContactPiiNotice({ question }: Readonly<{ question: ContactQuestion }>) {
  const { t } = useTranslation('feedbackForms')
  const inWorkspace = useCurrentWorkspace() !== null
  // (the form's scope: the current workspace's settings inside one, the deployment's outside)
  const { data } = useSourceSettings('workspace')
  const pii = data?.formsPii ?? null
  if (pii === null || pii === 'allow' || !asksPersonalData(question)) return null
  // (inside a workspace its own settings page, which every workspace admin opens; Administration's Workspaces tab is
  // for the deployment's admins only)
  const to = inWorkspace ? WORKSPACE_SETTINGS_PATH : adminPath({ tab: 'access', section: 'policies' })
  return (
    <Notice variant="banner" tone="warn" role="note" icon={ShieldAlert}
      text={t(pii === 'summary_only' ? 'contact.summaryOnly' : 'contact.redacted')}
      action={{ label: t('contact.redactedLink'), to }} />
  )
}
