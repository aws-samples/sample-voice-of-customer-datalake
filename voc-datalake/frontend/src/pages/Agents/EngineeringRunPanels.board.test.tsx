/**
 * @fileoverview The board's task history (EngineeringRunPanels.tsx `BoardPanel`): a task that moves to one state twice
 * in the same second lists both moves, each with a key of its own.
 */
import { describe, it, expect, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import { defined } from '@test/defined'
import { BoardPanel } from './EngineeringRunPanels'
import type { EngineeringTask } from '../../api/engineeringRunsApi'

const MOVE = { state: 'open', at: '2026-12-21T22:00:00Z', by: 'coordinator', op: 'move', attempt: 1 }

const TASK: EngineeringTask = {
  task_id: 'T1', role: 'fixer', state: 'open', title: 'Fix the sort', attempt: 1, priority: 0, parent_task: null,
  lease: null, updated_by: 'coordinator', updated_at: MOVE.at, history: [MOVE, { ...MOVE, attempt: 2 }],
}

describe('BoardPanel: a task\'s history', () => {
  it('lists two moves to one state in the same second, with no duplicate list key', () => {
    const errors = vi.spyOn(console, 'error').mockImplementation(() => undefined)
    render(<BoardPanel tasks={[TASK]} />)
    const history = defined(screen.getByText('History (2)').closest('details') ?? undefined, 'the history')
    expect(within(history).getAllByRole('listitem', { hidden: true })).toHaveLength(2)
    const keyWarnings = errors.mock.calls.filter((call) => call.some((part) => String(part).includes('same key')))
    errors.mockRestore()
    expect(keyWarnings).toStrictEqual([])
  })
})
