/**
 * Since 8.00.00 the shared stores are split per workspace on every deployment: the note that a workspace shows the
 * deployment's data renders nothing in a workspace (it reads no answer at all, so an older server's
 * `deployment_shared: true` cannot bring it back), and the pages that once carried it no longer place it.
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, describe, expect, it } from 'vitest'
import { render } from '@testing-library/react'
import { ACME } from '../test/workspaceFixtures'
import { setCurrentWorkspace } from './currentWorkspace'
import DeploymentDataNotice from './DeploymentDataNotice'

afterEach(() => { setCurrentWorkspace(null) })

describe('DeploymentDataNotice', () => {
  it.each([[false], [true]])('renders nothing in a workspace (a projects page: %s)', (projects) => {
    setCurrentWorkspace(ACME)
    const { container } = render(<DeploymentDataNotice projects={projects} />)
    expect(container).toBeEmptyDOMElement()
  })
})

describe('the pages that once carried the note no longer place it', () => {
  it.each([
    'Projects/Projects.tsx', 'ProjectDetail/ProjectDetail.tsx', 'Prioritization/Prioritization.tsx',
    'Company/Company.tsx', 'Home/Home.tsx', 'Connect/Connect.tsx',
  ])('%s', (page) => {
    const source = readFileSync(join(__dirname, '..', 'pages', page), 'utf8')
    expect(source).not.toContain('DeploymentDataNotice')
  })
})
