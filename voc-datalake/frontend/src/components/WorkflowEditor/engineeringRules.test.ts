/**
 * The editor's port of an engineering flow's rules gives the server's answers: every case of the shared fixture
 * (`src/test/engineeringFlows.json`, written from `lambda/shared/workflow_schema.py`) gets the same errors here.
 */
import { describe, expect, it } from 'vitest'
import { z } from 'zod'
import flows from '../../test/engineeringFlows.json'
import { REMOVED_STEP_MESSAGES, engineeringParamsIssues, isRemovedStepType } from './engineeringRules'
import { validateLocally } from './graphRules'
import { idStep } from '@test/workflowFixtures'
import { ENGINEERING_NODE_TYPES, REMOVED_ENGINEERING_NODE_TYPES } from '@stream/assistant/tools/agent-limits'

const cases = z.array(z.object({
  name: z.string(),
  definition: z.unknown(),
  errors: z.array(z.object({ message: z.string(), node_id: z.string().optional() })),
})).parse(flows)

describe('engineering flows: the editor answers as the server does', () => {
  it.each(cases.map((c) => [c.name, c] as const))('%s', (_name, c) => {
    const local = validateLocally(c.definition).map((issue) => (
      issue.node_id === undefined ? { message: issue.message } : { message: issue.message, node_id: issue.node_id }
    ))
    expect(local).toStrictEqual(c.errors)
  })
})

describe('engineeringParamsIssues', () => {
  it('passes a step with sound settings and a step kind it does not check', () => {
    expect(engineeringParamsIssues('agent', { role: 'fixer', skill_version: 'v3', budget_share: 0.5 })).toStrictEqual([])
    expect(engineeringParamsIssues('quality_gate', { reviewers: [{ name: 'quality' }, { name: 'docs', focus: 'f', advisory: true }] }))
      .toStrictEqual([])
    expect(engineeringParamsIssues('reduce', { anything: true })).toStrictEqual([])
  })

  it.each([
    ['agent', { role: 'fixer', model: '' }],
    ['agent', { role: 'fixer', budget_share: Number.POSITIVE_INFINITY }],
    ['quality_gate', { final_go_model: null }],
    ['quality_gate', { packs: [{}] }],
    ['quality_gate', { reviewers: [{ name: 'quality' }, { name: 'quality' }] }],
    ['quality_gate', { reviewers: [{ name: 'Docs', focus: 'f' }] }],
    ['quality_gate', { reviewers: [] }],
    ['board', { posters: ['hunter'], claimers: ['fixer', 'fixer'] }],
  ] as const)('refuses %s %j', (kind, params) => {
    expect(engineeringParamsIssues(kind, params)).not.toStrictEqual([])
  })

  it('words every removed step type, and offers none as a step (8.00.00, G248)', () => {
    const sorted = (types: readonly string[]) => [...types].sort((a, b) => a.localeCompare(b))
    expect(sorted(Object.keys(REMOVED_STEP_MESSAGES))).toStrictEqual(sorted(REMOVED_ENGINEERING_NODE_TYPES))
    const offered: readonly string[] = ENGINEERING_NODE_TYPES
    expect(REMOVED_ENGINEERING_NODE_TYPES.filter((type) => offered.includes(type))).toStrictEqual([])
    expect(['memory', 'learning_loop', 'map'].map(isRemovedStepType)).toStrictEqual([true, true, false])
  })

  it('checks a plan check\'s settings in the server\'s words (7.608.00)', () => {
    expect(engineeringParamsIssues('plan_check', { reviewer: 'plan-reviewer@latest', planner: 'hunter', max_rounds: 2 }))
      .toStrictEqual([])
    expect(engineeringParamsIssues('plan_check', { reviewer: 'plan-reviewer@latest', planner: 'hunter', assert: [] }))
      .toStrictEqual([])
    expect(engineeringParamsIssues('plan_check', { reviewer: 'commit-reviewer@latest', planner: 'builder', max_rounds: 4, packs: 'auto' }))
      .toStrictEqual([
        "a plan check's settings are assert, max_rounds, planner, reviewer",
        "a plan check's params.reviewer is plan-reviewer@latest",
        "a plan check's params.planner is one of coordinator, hunter",
        "a plan check's params.max_rounds is a whole number from 1 to 3",
      ])
  })
})

describe('a plan check\'s arrows (7.608.00)', () => {
  const node = idStep
  const edge = (source: string, target: string, label?: string) => (
    { id: `${source}-${target}-${label ?? ''}`, source, target, ...(label === undefined ? {} : { label }) })
  const definition = (edges: ReturnType<typeof edge>[]) => ({
    schema: 'voc-workflow/2', name: 'Bug hunt and fix', loops: [],
    nodes: [node('start', 'start'), node('hunt', 'agent', { role: 'hunter', budget_share: 0.3 }),
      node('check', 'plan_check', { reviewer: 'plan-reviewer@latest', planner: 'hunter' }),
      node('board', 'board', { posters: ['coordinator'], claimers: ['fixer', 'committer'] }),
      node('gate', 'quality_gate', { max_rounds: 3, packs: 'auto' }), node('pr', 'stop_at_pr'),
      node('human', 'end', { status: 'needs_human' })],
    edges,
  })
  const base = [edge('start', 'hunt'), edge('hunt', 'check'), edge('check', 'board', 'pass'), edge('board', 'gate'),
    edge('gate', 'pr', 'pass'), edge('gate', 'human', 'fail')]
  const messages = (edges: ReturnType<typeof edge>[]) => validateLocally(definition(edges)).map((issue) => issue.message)

  it('passes both labelled arrows, the fail to a person, and names a missing or misplaced one as the server does', () => {
    expect(messages([...base, edge('check', 'human', 'fail')])).toStrictEqual([])
    expect(messages(base)).toContain("a plan check needs a 'pass' arrow (the plan approved) and a 'fail' arrow (sent back "
      + 'past its rounds), every arrow labelled')
    expect(messages([...base, edge('check', 'pr', 'fail')])).toContain("a plan check's 'fail' arrow goes to a human "
      + 'decision point (an end step that needs a human)')
  })
})
