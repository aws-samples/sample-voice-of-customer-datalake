/**
 * Administration's Deployment-scope editors whose writes moved into default (the route split, slice E): once
 * `GET /me/workspaces` says `deployment_moved`, Categories, Dimensions and the deployment brand each show where
 * their settings went, linking to default's own editor (workspace/MovedToDefaultNotice.tsx `DeploymentScoped`).
 * The real sections, so a wrapper taken off one of them fails here.
 */
import { afterEach, describe, expect, it } from 'vitest'
import { act, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { renderWithQueryClient } from '@test/query-client'
import { TestRouter } from '@test/TestRouter'
import { setDeploymentMoved } from '../../workspace/workspacesRequired'
import { CategoriesSection } from './SettingsSections'
import { DimensionsSection } from './DataGovernanceSections'
import DeploymentBrandCard from './DeploymentBrandCard'

afterEach(() => act(() => setDeploymentMoved(false)))

const EDITORS: readonly (readonly [string, ReactNode, string])[] = [
  ['Categories', <CategoriesSection key="c" apiEndpoint="https://api.example.com" />, '/workspace/default/workspace-settings'],
  ['Dimensions', <DimensionsSection key="d" />, '/workspace/default/workspace-settings'],
  ['the deployment brand', <DeploymentBrandCard key="b" />, '/workspace/default/admin/general#brand'],
]

describe("once the deployment has moved into default, Administration's moved editors say where they went", () => {
  it.each(EDITORS)('%s', (_name, editor, href) => {
    act(() => setDeploymentMoved(true))
    renderWithQueryClient(<TestRouter initialEntries={['/admin']}>{editor}</TestRouter>)
    expect(screen.getByTestId('moved-to-default')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Open them in the default workspace' })).toHaveAttribute('href', href)
  })
})
