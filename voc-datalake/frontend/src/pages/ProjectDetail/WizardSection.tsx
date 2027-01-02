/**
 * WizardSection - Renders the active wizard based on wizard state
 */
import { DocWizard } from './DocWizard'
import {
  PersonaWizard, ResearchWizard, MergeWizard,
} from './Wizards'
import type {
  PersonaToolConfig, ResearchToolConfig, DocToolConfig, MergeToolConfig,
} from './types'
import type {
  ProjectDocument,
} from '../../api/types'
import type {
  ProjectPersona,
} from '../../api/projectTypes'
import type { ContextConfig } from '../../components/DataSourceWizard/types'

type WizardType = 'persona' | 'research' | 'doc' | 'merge' | null

interface WizardSectionProps {
  readonly activeWizard: WizardType
  readonly projectId: string
  readonly personas: ProjectPersona[]
  readonly documents: ProjectDocument[]
  readonly contextConfig: ContextConfig
  readonly personaConfig: PersonaToolConfig
  readonly researchConfig: ResearchToolConfig
  readonly docConfig: DocToolConfig
  readonly mergeConfig: MergeToolConfig
  readonly generating: string | null
  /** Why each wizard's last start was refused (the doc start's names each type, 7.223.00). */
  readonly personaStartError?: unknown
  readonly researchStartError?: unknown
  readonly docStartError?: unknown
  readonly mergeStartError?: unknown
  readonly onContextChange: (c: ContextConfig) => void
  readonly onPersonaConfigChange: (c: PersonaToolConfig) => void
  readonly onResearchConfigChange: (c: ResearchToolConfig) => void
  readonly onDocConfigChange: (c: DocToolConfig) => void
  readonly onMergeConfigChange: (c: MergeToolConfig) => void
  readonly onClose: () => void
  readonly onSubmitPersona: () => void
  readonly onSubmitResearch: () => void
  readonly onSubmitDoc: () => void
  readonly onSubmitMerge: () => void
  /** Open a document by id (the doc wizard's hand-written PR/FAQ / PRD). */
  readonly onOpenDocument?: (documentId: string) => void
}

export default function WizardSection({
  activeWizard,
  projectId,
  personas,
  documents,
  contextConfig,
  personaConfig,
  researchConfig,
  docConfig,
  mergeConfig,
  generating,
  personaStartError,
  researchStartError,
  docStartError,
  mergeStartError,
  onContextChange,
  onPersonaConfigChange,
  onResearchConfigChange,
  onDocConfigChange,
  onMergeConfigChange,
  onClose,
  onSubmitPersona,
  onSubmitResearch,
  onSubmitDoc,
  onSubmitMerge,
  onOpenDocument,
}: WizardSectionProps) {
  if (activeWizard === 'persona') {
    return (
      <PersonaWizard
        projectId={projectId}
        personas={personas}
        documents={documents}
        contextConfig={contextConfig}
        personaConfig={personaConfig}
        generating={generating}
        startError={personaStartError}
        onContextChange={onContextChange}
        onPersonaConfigChange={onPersonaConfigChange}
        onClose={onClose}
        onSubmit={onSubmitPersona}
      />
    )
  }

  if (activeWizard === 'research') {
    return (
      <ResearchWizard
        projectId={projectId}
        personas={personas}
        documents={documents}
        contextConfig={contextConfig}
        researchConfig={researchConfig}
        generating={generating}
        startError={researchStartError}
        onContextChange={onContextChange}
        onResearchConfigChange={onResearchConfigChange}
        onClose={onClose}
        onSubmit={onSubmitResearch}
      />
    )
  }

  if (activeWizard === 'doc') {
    return (
      <DocWizard
        projectId={projectId}
        personas={personas}
        documents={documents}
        contextConfig={contextConfig}
        docConfig={docConfig}
        generating={generating}
        startError={docStartError}
        onContextChange={onContextChange}
        onDocConfigChange={onDocConfigChange}
        onClose={onClose}
        onSubmit={onSubmitDoc}
        onOpenDocument={onOpenDocument}
      />
    )
  }

  if (activeWizard === 'merge') {
    return (
      <MergeWizard
        personas={personas}
        documents={documents}
        contextConfig={contextConfig}
        mergeConfig={mergeConfig}
        generating={generating}
        startError={mergeStartError}
        onContextChange={onContextChange}
        onMergeConfigChange={onMergeConfigChange}
        onClose={onClose}
        onSubmit={onSubmitMerge}
      />
    )
  }

  return null
}
