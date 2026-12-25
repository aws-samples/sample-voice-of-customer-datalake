/**
 * Taxonomy → Dimensions and Privacy & access → Source policies (7.59.00, DataGovernanceSections.tsx): each a card with
 * its heading and one line, the deployment's editor inside (the scope `deployment`, from any address), and the
 * erasure panels as the `#erasure` card a link focuses.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { act, render, screen } from '@testing-library/react'
import { TestRouter } from '@test/TestRouter'
import { useConfigScope } from '../../workspace/configScope'
import { setDeploymentMoved, setWorkspacesRequired } from '../../workspace/workspacesRequired'

vi.mock('../../workspace/WorkspaceConfigNotice', () => ({ default: () => <p>Workspace notice</p> }))
vi.mock('../../components/DimensionsManager/DimensionsManager', () => ({
  default: function Dimensions() { return <p data-testid="dimensions">scope: {useConfigScope()}</p> },
}))
vi.mock('../../components/SourcesManager/SourcesManager', () => ({
  default: function Sources({ erasureId }: { readonly erasureId?: string }) {
    return <p data-testid="sources">scope: {useConfigScope()}, erasure: {erasureId}</p>
  },
  MovedSourcePolicies: function Moved({ erasureId }: { readonly erasureId?: string }) {
    return <p data-testid="moved-sources">scope: {useConfigScope()}, erasure: {erasureId}</p>
  },
}))

const { DimensionsSection, SourcePoliciesSection } = await import('./DataGovernanceSections')

afterEach(() => act(() => { setDeploymentMoved(false); setWorkspacesRequired(false) }))

describe('the data-governance sections', () => {
  it("heads Dimensions with its line and edits the deployment's", () => {
    render(<DimensionsSection />)
    expect(screen.getByRole('heading', { level: 2, name: 'Dimensions' })).toBeInTheDocument()
    expect(screen.getByTestId('dimensions')).toHaveTextContent('scope: deployment')
  })

  it("heads Source policies with its line, edits the deployment's, and anchors the erasure panels", () => {
    render(<SourcePoliciesSection />)
    expect(screen.getByRole('heading', { level: 2, name: 'Source policies' })).toBeInTheDocument()
    expect(screen.getByTestId('sources')).toHaveTextContent('scope: deployment, erasure: admin-card-erasure')
  })
})

// The route split's Sources item ((e4), a precondition of lifting `run --apply`): once moved the profiles are
// default's, while the retention windows and the erasure panels stay here, the windows with a Save of their own.
describe('Source policies once the deployment has moved into default', () => {
  it("says the profiles are default's, linking to default's settings", () => {
    act(() => setDeploymentMoved(true))
    render(<TestRouter initialEntries={['/admin']}><SourcePoliciesSection /></TestRouter>)
    expect(screen.getByRole('link', { name: 'Open them in the default workspace' }))
      .toHaveAttribute('href', '/workspace/default/workspace-settings')
  })

  it('keeps the windows and the erasure panels, anchored, and not the profiles editor', () => {
    act(() => setDeploymentMoved(true))
    render(<TestRouter initialEntries={['/admin']}><SourcePoliciesSection /></TestRouter>)
    expect([screen.getByTestId('moved-sources').textContent, screen.queryByTestId('sources')])
      .toStrictEqual(['scope: deployment, erasure: admin-card-erasure', null])
  })
})

// 8.00.00: on a deployment born on workspaces the deployment's dimensions and profiles classify and redact nothing
// (each workspace's are its own): the sections link to the workspace's settings, and Source policies keeps the
// platform's retention windows and the erasure panels.
describe('on a deployment born on workspaces', () => {
  it("replaces the deployment's dimensions with a link to the workspace's settings", () => {
    act(() => setWorkspacesRequired(true))
    render(<TestRouter initialEntries={['/admin']}><DimensionsSection /></TestRouter>)
    expect(screen.queryByTestId('dimensions')).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: "Open this workspace's settings" })).toHaveAttribute('href', '/workspace-settings')
  })

  it('keeps the windows and the erasure panels, not the profiles editor', () => {
    act(() => setWorkspacesRequired(true))
    render(<TestRouter initialEntries={['/admin']}><SourcePoliciesSection /></TestRouter>)
    expect(screen.getByTestId('per-workspace-settings')).toBeInTheDocument()
    expect([screen.getByTestId('moved-sources').textContent, screen.queryByTestId('sources')])
      .toStrictEqual(['scope: deployment, erasure: admin-card-erasure', null])
  })
})
