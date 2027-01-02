/**
 * @fileoverview A model choice and an agent's model in words (7.58.00): "Opus 5.5", "Auto", another id as it is; an
 * agent's model, the one its launch asked for, by its short name with its harness ("Opus 5.5 · Kiro CLI"; 7.615.00:
 * "Kiro CLI" or "Native harness (Bedrock)", each with its line, `modelChoice.harnessLabel` and `harnessLine`).
 *
 * @module pages/Agents/modelChoiceText
 */
import { useTranslation } from 'react-i18next'
import { modelShortName } from '../../components/WorkflowEditor/nodes/nodeText'
import { BEDROCK_MODELS, GPT_NAMES, KIRO_MODELS, isBedrockChoice, isNamedChoice } from './modelChoice'

/** What the run page knows of an agent's model (the overview's agent). */
export interface AgentModel {
  readonly model: string | null
  readonly harness: 'native' | 'kiro'
}

export function useModelChoiceText() {
  const { t } = useTranslation('agents')
  const choice = (value: string): string => {
    if (!isNamedChoice(value)) return value
    if (value === 'auto') return t('modelChoice.auto')
    // (7.607.00: a GPT choice by its model's name, Kiro's alone)
    return isBedrockChoice(value) ? modelShortName(BEDROCK_MODELS[value]) : GPT_NAMES[KIRO_MODELS[value]] ?? value
  }
  const model = (id: string): string => {
    if (id === 'auto') return t('modelChoice.auto')
    return GPT_NAMES[id] ?? modelShortName(id)
  }
  /** The agent's model and harness in words; null when its launch named none. */
  const agent = (used: AgentModel): string | null => {
    if (used.model === null || used.model === '') return null
    return t('modelChoice.onHarness', { model: model(used.model), harness: t(`modelChoice.harnessLabel.${used.harness}`) })
  }
  return { choice, model, agent }
}
