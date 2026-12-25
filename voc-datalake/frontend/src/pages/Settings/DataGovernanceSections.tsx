/**
 * @fileoverview The admin-only Dimensions (Taxonomy → Dimensions) and Source policies (Privacy & access → Source
 * policies) sections of Administration.
 * @module pages/Settings/DataGovernanceSections
 */
import { useTranslation } from 'react-i18next'
import { Layers, ShieldCheck } from 'lucide-react'
import DimensionsManager from '../../components/DimensionsManager/DimensionsManager'
import SourcesManager, { MovedSourcePolicies } from '../../components/SourcesManager/SourcesManager'
import { SectionHeader } from '../Company/ContextParts'
import WorkspaceConfigNotice from '../../workspace/WorkspaceConfigNotice'
import MovedToDefaultNotice, { DeploymentScoped } from '../../workspace/MovedToDefaultNotice'
import { useDeploymentMoved } from '../../workspace/workspacesRequired'
import { ConfigScopeContext } from '../../workspace/configScope'
import { cardAnchorId } from './adminTabLabels'
import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'

function Section({ icon, title, description, children }: Readonly<{
  icon: LucideIcon; title: string; description: string; children: ReactNode
}>) {
  return (
    <div className="card">
      <SectionHeader icon={icon} title={title} description={description} />
      {children}
    </div>
  )
}

export function DimensionsSection() {
  const { t } = useTranslation('settings')
  return (
    <Section icon={Layers} title={t('dimensions.title')} description={t('dimensions.description')}>
      {/* The deployment's dimensions from any address (inside a workspace the notice says so); once the deployment
          has moved into default, default's (the route split): the notice says where. */}
      <DeploymentScoped to="/workspace-settings">
        <WorkspaceConfigNotice />
        <ConfigScopeContext.Provider value="deployment"><DimensionsManager /></ConfigScopeContext.Provider>
      </DeploymentScoped>
    </Section>
  )
}

/**
 * Source policies: source profiles, then the erasure panels (`/admin/access/policies#erasure` focuses them). Once the
 * deployment has moved into default (the route split's Sources item, (e4)) the profiles are default's: the section says
 * so, linking to default's settings, and keeps the platform's retention windows, with a Save of their own, and the
 * erasure panels.
 */
export function SourcePoliciesSection() {
  const { t } = useTranslation('settings')
  const moved = useDeploymentMoved()
  const erasureId = cardAnchorId('erasure')
  return (
    <Section icon={ShieldCheck} title={t('sources.title')} description={t('sources.description')}>
      {moved ? (
        <>
          <MovedToDefaultNotice path="/workspace-settings" />
          <ConfigScopeContext.Provider value="deployment"><MovedSourcePolicies erasureId={erasureId} /></ConfigScopeContext.Provider>
        </>
      ) : (
        <>
          {/* The deployment's profiles, beside the deployment's erasure panels, from any address. */}
          <WorkspaceConfigNotice />
          <ConfigScopeContext.Provider value="deployment"><SourcesManager erasureId={erasureId} /></ConfigScopeContext.Provider>
        </>
      )}
    </Section>
  )
}
