/**
 * Administration's deployment-level taxonomy editors (8.00.00): kept on a deployment before its migration, replaced on
 * a deployment born on workspaces by a line and a link to the workspace's settings, and after the move by the move's
 * notice.
 */
import { afterEach, describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { TestRouter } from '../test/TestRouter'
import WorkspaceTaxonomyGate from './WorkspaceTaxonomyGate'
import { setDeploymentMoved, setWorkspacesRequired } from './workspacesRequired'

function renderGate() {
  return render(<TestRouter><WorkspaceTaxonomyGate><p>the deployment's editor</p></WorkspaceTaxonomyGate></TestRouter>)
}

afterEach(() => {
  setWorkspacesRequired(false)
  setDeploymentMoved(false)
})

describe('WorkspaceTaxonomyGate', () => {
  it("keeps the deployment's editor on a deployment before its migration", () => {
    renderGate()
    expect(screen.getByText("the deployment's editor")).toBeInTheDocument()
    expect(screen.queryByTestId('per-workspace-settings')).not.toBeInTheDocument()
  })

  it("replaces the editor with a link to the workspace's settings on a deployment born on workspaces", () => {
    setWorkspacesRequired(true)
    renderGate()
    expect(screen.queryByText("the deployment's editor")).not.toBeInTheDocument()
    expect(screen.getByTestId('per-workspace-settings')).toHaveTextContent(/classify and redact nothing/)
    expect(screen.getByRole('link', { name: "Open this workspace's settings" })).toHaveAttribute('href', '/workspace-settings')
  })

  it("shows the move's notice once the deployment moved into default", () => {
    setWorkspacesRequired(true)
    setDeploymentMoved(true)
    renderGate()
    expect(screen.queryByText("the deployment's editor")).not.toBeInTheDocument()
    expect(screen.getByTestId('moved-to-default')).toBeInTheDocument()
    expect(screen.queryByTestId('per-workspace-settings')).not.toBeInTheDocument()
  })
})
