/**
 * e2e/shard-groups.txt (`run-sharded.sh --groups`) holds every production spec exactly once, so a new spec cannot be
 * left out of a grouped run; and the runner refuses a groups file it cannot use before it starts anything.
 */
import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

const E2E_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const GROUPS_FILE = path.join(E2E_ROOT, 'shard-groups.txt')

/** Specs that never run in a grouped production run, and why (README). */
const NOT_GROUPED: Readonly<Record<string, string>> = {
  'tests/s1-a-data.spec.ts': 'QA track s1 only (writes feedback that cannot be deleted)',
  'tests/s1-b-assistant.spec.ts': 'QA track s1 only',
  'tests/s2-agents.spec.ts': 'QA track s2: runs alone with --project=admin --no-deps',
  'tests/s2-workflow-rebuild.spec.ts': 'QA track s2: runs alone with --project=admin --no-deps',
  'tests/csv-dataset-update.spec.ts': 'dev mock only (writes feedback)',
  'tests/import-wizard.spec.ts': 'dev mock only (writes feedback and an imported form)',
  'tests/workspaces.spec.ts': 'dev mock only (it needs the mock\'s two fictional workspaces)',
  'tests/workspace-admin.spec.ts': 'dev mock only (creates a workspace and changes memberships, which a deployment cannot undo yet)',
  'tests/cross-workspace.spec.ts': 'dev mock only (it needs the mock\'s two fictional workspaces)',
  'tests/workspace-tabs.spec.ts': 'the dev mock\'s @switched pass, and live only on a fresh stack with E2E_TABS_A and E2E_TABS_B (the owner\'s step 3)',
  'tests/workspace-first-run.spec.ts': 'dev mock only (the mock answers as a deployment born on workspaces; none is deployed yet)',
  'tests/deployment-data-notice.spec.ts': 'dev mock only (it needs the mock\'s fictional workspaces)',
  'tests/workspace-source-erasure.spec.ts': 'dev mock only (it starts an erasure job in a mock workspace)',
  'tests/workspace-says-what-holds.spec.ts': 'dev mock only (the mock\'s workspaces; it creates one and deletes it)',
  'tests/connector-app-names.spec.ts': 'dev mock only (its plain save creates a connector that imports reviews on its schedule)',
  'tests/boards-workspace.spec.ts': 'dev mock only (it needs the mock\'s fictional workspaces and makes a board in one)',
  'tests/boards-public-workspace.spec.ts': 'dev mock only (it needs the mock\'s fictional northwind-labs workspace and a stored board session)',
  'tests/workspace-category-access.spec.ts': 'dev mock only (it needs the mock\'s fictional workspaces and sets a member\'s access in one)',
  'tests/promote-refused.spec.ts': 'dev mock only (it needs the mock\'s fictional workspaces)',
  'tests/participant-settings-refused.spec.ts': 'dev mock only (it needs the mock\'s fictional workspaces)',
  'tests/radar-workspace-brands.spec.ts': 'dev mock only (it needs the mock\'s fictional workspaces and sets a workspace\'s Radar brand list)',
  'tests/radar-workspace-exa.spec.ts': 'dev mock only (it needs the mock\'s fictional workspaces and sets a workspace\'s Exa key)',
  'tests/connect-pin-workspace.spec.ts': 'dev mock only (it needs the mock\'s two workspaces and makes tokens)',
  'tests/assistant-workspace-plan.spec.ts': 'dev mock only (it needs the mock\'s fictional workspaces and its scripted assistant)',
  'tests/library.spec.ts': 'dev mock only (it needs the mock\'s fictional workspaces and turns the mock\'s projects switch)',
  'tests/workspace-lifecycle.spec.ts': 'opt-in, runs alone (E2E_WORKSPACE_LIFECYCLE=1 --project=admin): its workspace sends the admin test user\'s pages outside /workspace/ into it until the delete job removes it',
  'tests/document-canvas.spec.ts': 'dev mock only (its viewer step needs the mock read-only project)',
  'tests/document-canvas-a11y.spec.ts': 'dev mock only (its viewer step needs the mock read-only project)',
  'tests/document-sections.spec.ts': 'dev mock only (the counts are the mock project\'s)',
  'tests/document-canvas-perf.spec.ts': 'dev mock only (writes two long documents; mock only, as the canvas spec)',
  'tests/prototype-feedback.spec.ts': 'dev mock only (builds two prototype versions, an LLM job on a deployment)',
  'tests/prototype-back.spec.ts': 'dev mock only (builds prototypes and writes versions)',
  'tests/prototype-draft.spec.ts': 'dev mock only (builds prototypes and writes versions)',
  'tests/prototype-incorporate.spec.ts': 'dev mock only (builds prototypes, writes versions, marks and replies)',
  'tests/prototype-walkthrough.spec.ts': 'dev mock only (builds prototypes and writes versions)',
  'tests/source-default-pii.spec.ts': 'dev mock only (its save changes a deployment\'s default PII policy, never done to a live deployment)',
  'tests/erasure-board-ballots.spec.ts': 'dev mock only (it starts erasure jobs, which delete and de-identify a person\'s data on a deployment)',
  'tests/erasure-panels-moved.spec.ts': 'dev mock only (it starts erasure jobs, which delete data on a deployment, and sets the mock\'s moved switch)',
  'tests/plan-retry.spec.ts': 'dev mock only (its plan fails on purpose; a deployment\'s plan runs a real step)',
  'tests/plan-choice.spec.ts': 'dev mock only (its choosing step picks without a model; a deployment\'s makes a real model call)',
  'tests/erasure-review-copies.spec.ts': 'dev mock only (it reads the mock\'s seeded erasure job)',
  'tests/knowledge-refresh-marks.spec.ts': 'dev mock only (the review reads the deployment\'s own packs)',
  'tests/knowledge-reject.spec.ts': 'dev mock only (it writes a rejection)',
  'tests/knowledge-reworded.spec.ts': 'dev mock only (the review reads the deployment\'s own packs)',
  'tests/retention-windows.spec.ts': 'dev mock only (it changes a retention window, which deletes customer data on a deployment)',
  'tests/setup-guide-reviews.spec.ts': 'dev mock only (the guide reads the deployment\'s own repositories and approvers)',
  'tests/wizard-start-error.spec.ts': 'dev mock only (it starts generation jobs on the mock project)',
  'tests/registry-effort.spec.ts': 'dev mock only (it reads the mock\'s shipped engineering bundle: its cards\' efforts)',
  'tests/registry-model-choices.spec.ts': 'dev mock only (it needs the mock\'s harnesses)',
  'tests/fable-retention-held.spec.ts': 'dev mock only (it changes the mock\'s recorded data retention mode)',
  'tests/judgement-fable-setting.spec.ts': 'dev mock only (it turns the deployment\'s judgement seats setting on)',
  'tests/agents-own-workspace.spec.ts': 'dev mock only (it needs the mock\'s fictional workspaces with their own agents)',
  'tests/agent-header-phone.spec.ts': 'dev mock only (it reads the mock\'s seeded agent)',
  'tests/prototype-frame-height.spec.ts': 'dev mock only (it builds a prototype through the mock\'s job)',
  'tests/workflow-plan-check.spec.ts': 'dev mock only (it reads the mock\'s seeded Feature builder workflow)',
  'tests/merge-wizard-states.spec.ts': 'dev mock only (it reads the mock project\'s personas and documents)',
  'tests/persona-avatar-not-made.spec.ts': 'dev mock only (it regenerates an avatar on the mock project)',
  'tests/document-card-row.spec.ts': 'dev mock only (it gives the mock project\'s read two persona interviews)',
  'tests/section-new-menu.spec.ts': 'dev mock only (it reads the mock project\'s documents tab)',
  'tests/cleanup.spec.ts': 'the shared teardown, run by every group',
}

interface Group { name: string; tokens: string[] }

function groups(): Group[] {
  return fs.readFileSync(GROUPS_FILE, 'utf8').split('\n')
    .map((line) => line.split('#')[0]?.trim() ?? '')
    .filter((line) => line.length > 0)
    .map((line) => {
      const [name = '', ...tokens] = line.split(/\s+/)
      return { name, tokens }
    })
}

const specsOf = (group: Group): string[] => group.tokens.filter((t) => !t.startsWith('--') && !/^workers=\d+$/.test(t))

test('every production spec is in exactly one group, or listed as not grouped with a reason', () => {
  const listed = groups().flatMap(specsOf)
  const specs = fs.readdirSync(path.join(E2E_ROOT, 'tests')).filter((f) => f.endsWith('.spec.ts')).map((f) => `tests/${f}`)
  const expected = specs.filter((spec) => !(spec in NOT_GROUPED)).sort()
  expect([...listed].sort(), 'each spec once').toStrictEqual(expected)
  for (const spec of Object.keys(NOT_GROUPED)) expect(specs, `${spec} still exists`).toContain(spec)
})

test('group names are unique, and every token is a spec, workers=<n> or a --flag', () => {
  const all = groups()
  expect(new Set(all.map((g) => g.name)).size).toBe(all.length)
  for (const group of all) {
    expect(specsOf(group).length, `${group.name} names a spec`).toBeGreaterThan(0)
    for (const token of group.tokens) expect(token, group.name).toMatch(/^(tests\/[a-z0-9-]+\.spec\.ts|workers=[1-9]\d*|--[a-z-]+)$/)
  }
})

test('the runner refuses a missing groups file, a group without specs or one with only a comment, before it starts anything', () => {
  const out = fs.mkdtempSync(path.join(os.tmpdir(), 'voc-e2e-groups-'))
  const bad = path.join(out, 'groups.txt')
  fs.writeFileSync(bad, 'lonely\n')
  const commentOnly = path.join(out, 'comment-only.txt')
  fs.writeFileSync(commentOnly, 'notes # only a comment, no spec\n')
  for (const args of [['--groups'], ['--groups', path.join(out, 'missing.txt')], ['--groups', bad], ['--groups', commentOnly]]) {
    const run = spawnSync('bash', ['scripts/run-sharded.sh', ...args], {
      cwd: E2E_ROOT, env: { ...process.env, E2E_SHARD_OUT: path.join(out, 'run') },
    })
    expect(run.status, args.join(' ')).toBe(2)
  }
  expect(fs.existsSync(path.join(out, 'run'))).toBe(false)
  fs.rmSync(out, { recursive: true, force: true })
})
