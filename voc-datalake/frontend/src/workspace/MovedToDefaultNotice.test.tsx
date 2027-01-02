/**
 * A Deployment-scope editor whose writes moved into default (MovedToDefaultNotice.tsx `DeploymentScoped`): itself
 * before the move, and once `GET /me/workspaces` says `deployment_moved` (the route split, slice E) a line saying
 * where its settings went, with a full-page link to default's own editor of them.
 */
import { afterEach, describe, expect, it } from 'vitest'
import { act, render, screen } from '@testing-library/react'
import { TestRouter } from '@test/TestRouter'
import { DeploymentScoped } from './MovedToDefaultNotice'
import { setDeploymentMoved } from './workspacesRequired'

function renderAt(path: string) {
  return render(
    <TestRouter initialEntries={[path]}>
      <DeploymentScoped to="/workspace-settings"><p>The deployment&apos;s categories editor</p></DeploymentScoped>
    </TestRouter>,
  )
}

afterEach(() => act(() => setDeploymentMoved(false)))

describe('a Deployment-scope editor', () => {
  it('is itself before the move', () => {
    renderAt('/admin/data/categories')
    expect([screen.getByText("The deployment's categories editor"), screen.queryByTestId('moved-to-default')])
      .toStrictEqual([expect.anything(), null])
  })

  it("is the notice once moved, linking to default's own editor, never back to the page it is on", () => {
    act(() => setDeploymentMoved(true))
    renderAt('/admin/data/categories')
    expect(screen.queryByText("The deployment's categories editor")).toBeNull()
    expect(screen.getByRole('note')).toHaveTextContent(
      "Since this deployment moved into its default workspace, these settings are the default workspace's.")
    expect(screen.getByRole('link', { name: 'Open them in the default workspace' }))
      .toHaveAttribute('href', '/workspace/default/workspace-settings')
  })
})
