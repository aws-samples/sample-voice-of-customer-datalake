/**
 * Plan-mode approval cards: the propose_plan PlanCard (goal, ordered steps,
 * placeholders spelled out, "will ask again", limits; Approve and run / Change /
 * Decline) and the run_source, build_prototype and cancel_plan cards, each
 * running exactly its REST request.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'

const fetchApiDoubles = await vi.hoisted(async () => import('@test/fetchApiRoutes'))
vi.mock('../../api/client', fetchApiDoubles.clientWithMockedFetchApi)
vi.mock('../../store/authStore', async (importOriginal) => fetchApiDoubles.authStoreWithOriginal(importOriginal))

import { api } from '../../api/client'
import { resetExecutions } from './executionStore'
import { runNotFoundMessage, runStatusUnreadMessage } from './planExecutors'
import { planEnvironment } from './planEnvironment'
import { currentJobEnvironment } from './shown'
import { useConfigStore } from '../../store/configStore'
import { stubElementScrollIntoView } from '../../test/stubScrollTo'
import { adminFlag, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { approve, outcomeOf, renderApprovalCard, resumedToolMessage, writes } from '@test/approvalCardHarness'
import type { AssistantToolCall } from '../types'

beforeEach(() => {
  vi.clearAllMocks()
  resetFetchApi()
  resetExecutions()
  adminFlag.isAdmin = true
  useConfigStore.setState({ dateBasis: 'imported' })
  return stubElementScrollIntoView()
})

const PLAN = {
  schema: 'voc-plan/1',
  goal: 'Acme: project with personas',
  steps: [
    { id: 's1', pack: 'core', kind: 'write', title: 'Create the project',
      write: { tool: 'create_project', args: { name: 'Acme', description: '{{free}}' } }, produces: ['project_id'] },
    { id: 's2', pack: 'project', kind: 'write', after: ['s1'], title: 'Generate personas',
      write: { tool: 'generate_personas', args: { project_id: '{{s1.project_id}}', persona_count: 4 } }, produces: ['job_id'] },
    { id: 's3', pack: 'project', kind: 'wait', after: ['s2'], title: 'Wait for the personas',
      wait: { for: 'project_job', project_id: '{{s1.project_id}}', job_id: '{{s2.job_id}}' } },
  ],
}
const proposal = (plan: unknown = PLAN): AssistantToolCall => ({ id: 'c1', name: 'propose_plan', args: plan })
const renderPlan = (plan?: unknown) =>
  renderApprovalCard(proposal(plan), { kind: 'home', path: '/' }, { conversationId: 'conv_1' })
const step = (id: string) => within(screen.getByTestId(`plan-step-${id}`))

describe('propose_plan card', () => {
  it('shows the goal and every step in order with its page label', () => {
    renderPlan()
    expect(screen.getByText('Acme: project with personas')).toBeInTheDocument()
    expect(screen.getAllByTestId(/^plan-step-/).map((el) => el.dataset.testid)).toStrictEqual(['plan-step-s1', 'plan-step-s2', 'plan-step-s3'])
    expect(step('s2').getByText('Project')).toBeInTheDocument()
  })

  it('spells out references and free-text fields instead of raw placeholders', () => {
    renderPlan()
    expect(step('s2').getByText('← output of step 1 (project_id)')).toBeInTheDocument()
    expect(step('s1').getByText('written when it runs')).toBeInTheDocument()
    expect(screen.queryByText('{{s1.project_id}}')).not.toBeInTheDocument()
  })

  it('marks a never-pre-approvable tool "will ask again"', () => {
    renderPlan({ ...PLAN, steps: [...PLAN.steps, { id: 's4', pack: 'project', kind: 'write', after: ['s1'], title: 'Remove the draft',
      write: { tool: 'delete_document', args: { project_id: '{{s1.project_id}}', document_id: 'doc_1' } } }] })
    expect(step('s4').getByText('will ask again')).toBeInTheDocument()
    expect(step('s1').queryByText('will ask again')).not.toBeInTheDocument()
  })

  it('states the counts against the plan limits', () => {
    renderPlan()
    expect(screen.getByTestId('plan-limits')).toHaveTextContent('3 of 20 steps · 2 of 12 writes · 1 of 7 waits · 0 of 4 analyses')
  })

  it('Approve and run posts the plan with the conversation and the page context, and resumes with the plan id', async () => {
    routeFetchApi({ 'POST /agents/plans': () => ({ plan_id: 'pl_a1b2c3d4e5f6', status: 'approved' }) })
    useConfigStore.setState({ dateBasis: 'review' })
    // 8.01.00 (G183): the window and language the card was shown with, and the page's date basis.
    const env = planEnvironment(currentJobEnvironment(), 'review')
    const { user, onResolve } = renderPlan()
    await user.click(screen.getByRole('button', { name: 'Approve and run' }))
    await waitFor(() => expect(onResolve).toHaveBeenCalledTimes(1))
    expect(env.date_basis).toBe('review')
    expect(writes()).toStrictEqual([['/agents/plans', 'POST', { plan: PLAN, conversation_id: 'conv_1', env }]])
    expect(resumedToolMessage(onResolve, 'c1')).toMatchObject({ status: 'executed', data: { plan_id: 'pl_a1b2c3d4e5f6' } })
  })

  it('starts the row with Decline, apart from Change and Approve and run (two buttons a group, design system rule 10)', () => {
    renderPlan()
    const decline = screen.getByRole('button', { name: 'Decline' })
    const approve = screen.getByRole('button', { name: 'Approve and run' })
    expect([decline.parentElement === approve.parentElement, approve.parentElement?.querySelectorAll(':scope > button').length])
      .toStrictEqual([false, 2])
  })

  it('Change declines with a note that asks the assistant to revise the plan', async () => {
    const { user, onResolve } = renderPlan()
    await user.click(screen.getByRole('button', { name: 'Change' }))
    await user.type(screen.getByLabelText('What should change?'), 'use 3 personas')
    await user.click(screen.getByRole('button', { name: 'Ask for changes' }))
    const outcome = outcomeOf(onResolve)
    expect(outcome?.status).toBe('declined')
    expect(outcome?.status === 'declined' ? outcome.reason : '').toMatch(/change the plan.*use 3 personas.*propose it again/)
  })

  it('a plan naming an admin-only tool shows the problem to a non-admin and posts nothing on approve', async () => {
    adminFlag.isAdmin = false
    const { user, onResolve } = renderPlan({ schema: 'voc-plan/1', goal: 'Import', steps: [
      { id: 's1', pack: 'scrapers', kind: 'write', title: 'Import', write: { tool: 'run_source', args: { source: 'app_reviews_ios' } } }] })
    expect(screen.getByRole('alert')).toHaveTextContent('This plan has problems')
    await user.click(screen.getByRole('button', { name: 'Approve and run' }))
    await waitFor(() => expect(onResolve).toHaveBeenCalledTimes(1))
    const outcome = outcomeOf(onResolve)
    expect(outcome?.status === 'failed' ? outcome.error : '').toMatch(/^The plan was not started because it is invalid/)
    expect(writes()).toStrictEqual([])
  })
})

/** What `GET /sources/status?run_status&execution_id` answers when run_source reads its run back. */
const runRow = (answer: { source: string; status: string; execution_id?: string }) =>
  vi.spyOn(api, 'getSourceRunStatus').mockResolvedValue(answer)
const runSourceCard = (source = 'app_reviews_ios') =>
  renderApprovalCard({ id: 'c2', name: 'run_source', args: { source } }, { kind: 'scrapers', path: '/scrapers' })
const runAnswers = (answer: unknown, source = 'app_reviews_ios') => routeFetchApi({ [`POST /sources/${source}/run`]: () => answer })
/** An app_reviews_ios run started as run_1, its row read back as `arrange` sets, the card approved: its onResolve. */
async function approvedRunRead(arrange: () => unknown) {
  runAnswers({ success: true, message: 'ok', source: 'app_reviews_ios', execution_id: 'run_1' })
  arrange()
  const { user, onResolve } = runSourceCard()
  await approve(user, onResolve)
  return onResolve
}
/** The card approved, its run row reading back as run_1, running: the read's spy and the card's onResolve. */
async function approvedRunning() {
  const read = runRow({ source: 'app_reviews_ios', status: 'running', execution_id: 'run_1' })
  const { user, onResolve } = runSourceCard()
  await approve(user, onResolve)
  return { read, onResolve }
}
const failedError = (onResolve: Parameters<typeof outcomeOf>[0]) => {
  const outcome = outcomeOf(onResolve)
  return outcome?.status === 'failed' ? outcome.error : `not failed: ${outcome?.status ?? 'unresolved'}`
}

describe('run_source / build_prototype / cancel_plan cards', () => {
  it('run_source starts the source run, reads its run row back and resumes with its execution id', async () => {
    runAnswers({ success: true, message: 'ok', source: 'app_reviews_ios', execution_id: 'run_1' })
    const { read, onResolve } = await approvedRunning()
    expect(writes()).toStrictEqual([['/sources/app_reviews_ios/run', 'POST', undefined]])
    expect(read).toHaveBeenCalledWith('app_reviews_ios', { executionId: 'run_1' }, undefined)
    expect(resumedToolMessage(onResolve, 'c2')).toMatchObject({ status: 'executed', data: { source: 'app_reviews_ios', execution_id: 'run_1' } })
    expect(outcomeOf(onResolve)).toMatchObject({ summary: 'Started the app_reviews_ios import (execution run_1); it runs in the background.' })
  })

  it.each([
    ['an empty execution id', { success: true, message: 'ok', source: 'app_reviews_ios', execution_id: '' }],
    ['no execution id', { success: true, message: 'ok', source: 'app_reviews_ios' }],
  ])('run_source answered without a usable execution id is shown as an error, never "Started"', async (_name, answer) => {
    runAnswers(answer)
    const { read, onResolve } = await approvedRunning()
    const error = 'The app_reviews_ios import was not started: the server named no run. Try again.'
    expect(failedError(onResolve)).toBe(error)
    expect(await screen.findByText(error)).toBeInTheDocument()
    expect(screen.queryByText(/^Started/)).not.toBeInTheDocument()
    expect(read).not.toHaveBeenCalled()
  })

  it.each([
    ['answers never_run', () => runRow({ source: 'app_reviews_ios', status: 'never_run' })],
    ['answers another run', () => runRow({ source: 'app_reviews_ios', status: 'running', execution_id: 'run_0' })],
  ])('run_source whose run row read back is not this run reports the failure: the run may not have been recorded', async (_name, arrange) => {
    const onResolve = await approvedRunRead(arrange)
    const error = runNotFoundMessage('app_reviews_ios', 'run_1')
    expect(failedError(onResolve)).toBe(error)
    expect(error).toMatch(/run record was not found, so it may not have been recorded/)
    expect(await screen.findByText(error)).toBeInTheDocument()
  })

  it.each([
    ['cannot be read (unknown)', () => runRow({ source: 'app_reviews_ios', status: 'unknown' })],
    ['fails', () => vi.spyOn(api, 'getSourceRunStatus').mockRejectedValue(new Error('API Error: 500'))],
    ['answers no run record (no status)', () => runRow({ source: 'app_reviews_ios', status: '' })],
    ['answers a run with no execution id', () => runRow({ source: 'app_reviews_ios', status: 'running' })],
  ])('run_source whose run row cannot be read back says it started and its status could not be read, never a failure', async (_name, arrange) => {
    const onResolve = await approvedRunRead(arrange)
    expect(outcomeOf(onResolve)).toMatchObject({ status: 'executed', summary: runStatusUnreadMessage('app_reviews_ios', 'run_1') })
  })

  it('run_source of an S3 import reads its run back in the deployment, where it started', async () => {
    runAnswers({ success: true, message: 'ok', source: 's3_import', execution_id: 'run_s3' }, 's3_import')
    const read = runRow({ source: 's3_import', status: 'running', execution_id: 'run_s3' })
    const { user, onResolve } = runSourceCard('s3_import')
    await approve(user, onResolve)
    expect(read).toHaveBeenCalledWith('s3_import', { executionId: 'run_s3' }, 'deployment')
    expect(outcomeOf(onResolve)).toMatchObject({ summary: 'Started the s3_import import (execution run_s3); it runs in the background.' })
  })

  it('a 500 refusing the run (its row could not be written) is a failure, with no read-back', async () => {
    routeFetchApi({}, { missStatus: 500 })
    const { read, onResolve } = await approvedRunning()
    expect(failedError(onResolve)).toBe('The request failed (HTTP 500).')
    expect(screen.queryByText(/^Started/)).not.toBeInTheDocument()
    expect(read).not.toHaveBeenCalled()
  })

  it('run_source cannot be approved by a non-admin', () => {
    adminFlag.isAdmin = false
    renderApprovalCard({ id: 'c2', name: 'run_source', args: { source: 'app_reviews_ios' } }, { kind: 'scrapers', path: '/scrapers' })
    expect(screen.getByRole('button', { name: 'Approve' })).toBeDisabled()
  })

  it('build_prototype posts the build with the revised prototype as base and resumes with the job id', async () => {
    routeFetchApi({ 'POST /projects/proj_1/build-prototype': () => ({ success: true, job_id: 'job_9', status: 'pending', message: 'ok' }) }, { ignoreQuery: true })
    const args = { project_id: 'proj_1', title: 'Ancillaries', feedback: 'Bigger buttons', base_prototype_id: 'doc_7' }
    const { user, onResolve } = renderApprovalCard({ id: 'c3', name: 'build_prototype', args }, { kind: 'project', path: '/projects/proj_1', projectId: 'proj_1' })
    await approve(user, onResolve)
    expect(writes()).toStrictEqual([['/projects/proj_1/build-prototype', 'POST', expect.objectContaining({ title: 'Ancillaries', feedback: 'Bigger buttons', base_prototype_id: 'doc_7' })]])
    expect(resumedToolMessage(onResolve, 'c3')).toMatchObject({ status: 'executed', data: { job_id: 'job_9' } })
  })

  it('cancel_plan cancels that plan and reports its new status', async () => {
    routeFetchApi({ 'POST /agents/plans/pl_a1b2c3d4e5f6/cancel': () => ({ plan: { plan_id: 'pl_a1b2c3d4e5f6', status: 'cancelled', steps: [] } }) })
    const { user, onResolve } = renderApprovalCard({ id: 'c4', name: 'cancel_plan', args: { plan_id: 'pl_a1b2c3d4e5f6' } }, { kind: 'home', path: '/' })
    await approve(user, onResolve)
    expect(resumedToolMessage(onResolve, 'c4')).toMatchObject({ status: 'executed', data: { plan_id: 'pl_a1b2c3d4e5f6', status: 'cancelled' } })
  })
})
