/**
 * @fileoverview (7.616.00) A session's model fallback, under its header (the overview's agent `model_fallback`,
 * `engineering/run_overview.py`): its model declined to go on with the session's task (`refusal`), or Bedrock
 * refused it for the account's data retention (`retention_mode`), and the session went on with another model from
 * there; it says that a continuation starts on the session's own model again, so it never reads as the model it
 * runs on now. The session's
 * thread has the line it came from (its `fallback` item). A note, never an alert: nothing waits on the person. A
 * refusal's note is information (the info tint); the retention's points at readiness by this locale's own labels (the
 * Registry's Fable note names the same place), in the warning tint.
 *
 * @module pages/Agents/RunWorkspace/ModelFallbackNote
 */
import clsx from 'clsx'
import { useTranslation } from 'react-i18next'
import { useModelChoiceText } from '../modelChoiceText'
import type { AgentModelFallback } from '../../../api/engineeringRunsApi'

export function ModelFallbackNote({ fallback }: Readonly<{ fallback: AgentModelFallback | null }>) {
  const { t } = useTranslation('agents')
  const model = useModelChoiceText()
  if (fallback === null) return null
  const names = { from: model.model(fallback.from), to: model.model(fallback.to) }
  const refusal = fallback.why === 'refusal'
  const said = refusal
    ? t('engineeringRun.agent.modelFallback.refusal', { ...names, cost: t('runWorkspace.inspector.tab.cost') })
    : t('engineeringRun.agent.modelFallback.retention_mode', {
      ...names, page: t('shell.title'), tab: t('shell.tabs.agents'), setUp: t('automations.actions.set_up'),
      changeSetup: t('automations.menu.changeSetup'), readiness: t('automations.drawer.readiness'),
    })
  return (
    <p role="note" className={clsx('mt-1 rounded-md px-2 py-1 text-[12px] text-text break-words',
      refusal ? 'bg-info-subtle' : 'bg-warn-subtle')}>{said}</p>
  )
}
