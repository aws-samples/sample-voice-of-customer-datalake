/**
 * @fileoverview Who decides at a run's gate (8.00.00, lambda/shared/gate_decider.py): a person, the AI judge, or the AI
 * judge first. The workflow editor's settings set a workflow's; an agent's settings may override it (`inherit`: the
 * extra "As the workflow says", null). The hint says the rule the server keeps: the agent owner's way of working
 * bounds the option, whatever is picked here.
 *
 * @module components/GateDeciderField/GateDeciderField
 */
import { useTranslation } from 'react-i18next'
import { EnumSelectField } from '../LabeledField/EnumSelectField'
import { GATE_DECIDERS } from '../../api/workflowsApi'
import type { GateDecider } from '../../api/workflowsApi'

const INHERIT = 'workflow'
type Choice = GateDecider | typeof INHERIT

export interface GateDeciderFieldProps {
  /** The stored option; null = unset (a workflow's: a person; an agent's: its workflow's). */
  readonly value: GateDecider | null
  /** An agent's field: offers "As the workflow says" (null). */
  readonly inherit?: boolean
  readonly disabled?: boolean
  readonly onChange: (value: GateDecider | null) => void
}

export function GateDeciderField({ value, inherit = false, disabled = false, onChange }: GateDeciderFieldProps) {
  const { t } = useTranslation('agents')
  const choices: readonly Choice[] = inherit ? [INHERIT, ...GATE_DECIDERS] : GATE_DECIDERS
  const current: Choice = value ?? (inherit ? INHERIT : 'human')
  return (
    <EnumSelectField label={t('gateDecider.label')} hint={t('gateDecider.hint')} choices={choices} value={current}
      display={(choice) => t(`gateDecider.option.${choice}`)} disabled={disabled}
      onChange={(choice) => onChange(choice === INHERIT ? null : choice)} />
  )
}
