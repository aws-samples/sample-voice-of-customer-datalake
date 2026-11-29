/**
 * 7.172.00: the page offers the board admin's controls (the scoring setup's editor, a row's delete) by the board's
 * own answer, `board_admin` (projects_handler.py `is_board_admin`, the routes' `_require_board_admin`), never by the
 * deployment's admins group, which on a workspace's board is not the rule.
 */
import { describe, it, expect, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import './prioritization-mock-fixtures'
import { prioritizationMocks, DEFAULT_ROWS, resetPrioritizationPage } from './prioritization-fixtures'
import { renderUntilRow } from './prioritization-render-fixtures'
import { selectPrioritization } from './prioritizationRead'

describe('the board read', () => {
  it.each([
    ['true', true, true],
    ['absent (an older handler)', undefined, false],
    ['the string "true"', 'true', false],
    ['1', 1, false],
  ])('reads board_admin %s as %s', (_case, value, expected) => {
    expect(selectPrioritization({ scores: {}, rows: {}, board_admin: value }).boardAdmin).toBe(expected)
  })
})

describe('the board admin controls follow the board, not the admins group', () => {
  beforeEach(() => {
    resetPrioritizationPage()
  })

  it('offers the setup editor to a workspace admin outside the admins group', async () => {
    prioritizationMocks.isAdmin.mockReturnValue(false)
    prioritizationMocks.getPrioritizationScores.mockResolvedValue({ rows: DEFAULT_ROWS, scores: {}, board_admin: true })
    await renderUntilRow()

    await waitFor(() => { expect(screen.getByRole('button', { name: 'Scoring setup' })).toBeInTheDocument() })
    expect(screen.queryByRole('button', { name: 'How scoring works' })).toBeNull()
  })

  it('offers only the read-only view to an admins-group member the board does not let administer it', async () => {
    prioritizationMocks.isAdmin.mockReturnValue(true)
    prioritizationMocks.getPrioritizationScores.mockResolvedValue({ rows: DEFAULT_ROWS, scores: {}, board_admin: false })
    await renderUntilRow()

    await waitFor(() => { expect(screen.getByRole('button', { name: 'How scoring works' })).toBeInTheDocument() })
    expect(screen.queryByRole('button', { name: 'Scoring setup' })).toBeNull()
  })
})
