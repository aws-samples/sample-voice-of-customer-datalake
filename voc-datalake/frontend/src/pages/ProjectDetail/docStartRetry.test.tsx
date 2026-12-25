/**
 * 7.223.00: a PRD / PR-FAQ start that the API refuses no longer fails silently, and a retry
 * from the wizard never asks again for a job it saw start. Both types are asked for at once; one
 * refused is reported with its reason while the other's job runs, and a retry asks again for
 * the refused type only (under the title it would have had beside the other). Both refused:
 * both reported, both retried.
 */
import type { ReactNode } from 'react'
import { act, renderHook, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { ApiError } from '../../lib/errors'
import { createTestQueryClient } from '../../test/query-client'
import { DocStartError, startedSoFar } from './docStarts'
import { useProjectMutations } from './useProjectData'
import { useProjectWizardState } from './useProjectWizardState'

type GenerateBody = { doc_type: string; title: string }
const generateDocument = vi.hoisted(() => vi.fn<(projectId: string, body: GenerateBody) => Promise<unknown>>())
const mergeDocuments = vi.hoisted(() => vi.fn<(...args: unknown[]) => Promise<unknown>>())
vi.mock('../../api/projectsApi', () => ({ projectsApi: { generateDocument, mergeDocuments } }))

const STARTED = { success: true, job_id: 'job_1', status: 'pending', message: '' }
const NO_BOARDS = "Feedback board requests aren't available in workspaces yet: leave data_sources.feature_requests off."

function wrapper({ children }: { readonly children: ReactNode }) {
  return <QueryClientProvider client={createTestQueryClient()}>{children}</QueryClientProvider>
}

function renderStarts(docTypes: Array<'prd' | 'prfaq'>) {
  const onSuccess = vi.fn()
  const onError = vi.fn()
  const { result } = renderHook(() => {
    const wizard = useProjectWizardState()
    return { wizard, mutations: useProjectMutations({ id: 'proj_1', ...wizard, documents: [], onSuccess, onError }) }
  }, { wrapper })
  act(() => {
    result.current.wizard.setDocConfig((config) => ({ ...config, docTypes, title: 'Checkout revamp' }))
  })
  /** One click of the wizard's Generate: a retry passes what the last attempt started. */
  const submit = async (): Promise<DocStartError | null> => {
    const failure = await act(() => result.current.mutations.docMut
      .mutateAsync(startedSoFar(result.current.mutations.docMut.error))
      .then(() => null, (error: unknown) => asDocStartError(error)))
    // The hook's state follows the promise a tick later; the person's next click comes after it.
    await waitFor(() => { expect(result.current.mutations.docMut.isError).toBe(failure !== null) })
    return failure
  }
  return { result, submit, onSuccess, onError }
}

/** A start's failure, which must be a DocStartError (anything else fails the test here). */
function asDocStartError(error: unknown): DocStartError {
  if (!(error instanceof DocStartError)) throw new Error(`not a DocStartError: ${String(error)}`)
  return error
}

/** Each refusal as [type, the server's message or the error's class]. */
function refusals(failure: DocStartError | null): Array<[string, string]> {
  return (failure?.failures ?? []).map(({ docType, error }) => [docType, described(error)])
}

function described(error: unknown): string {
  if (error instanceof ApiError) return error.message
  return error instanceof Error ? error.name : String(error)
}

/** The doc types each call asked for, with the title each was asked under. */
function requested(): Array<[string, string]> {
  return generateDocument.mock.calls.map(([, body]) => [body.doc_type, body.title])
}

/** PRD refused (with a reason), PR/FAQ started. */
function refusePrdOnce(error: unknown = new ApiError(400, NO_BOARDS)): void {
  generateDocument.mockImplementation((_id, body) => (body.doc_type === 'prd'
    ? Promise.reject(error) : Promise.resolve(STARTED)))
}

/** Both asked for, the PRD refused and the PR/FAQ started; the calls cleared and the next start set to succeed. */
async function afterPrdRefused() {
  refusePrdOnce()
  const starts = renderStarts(['prd', 'prfaq'])
  await starts.submit()
  generateDocument.mockClear()
  generateDocument.mockResolvedValue(STARTED)
  return starts
}

/** Both types asked for and submitted once: what each refusal said and which started, beside the rendered hook. */
async function bothSubmitted() {
  const rendered = renderStarts(['prd', 'prfaq'])
  const failure = await rendered.submit()
  return { ...rendered, outcome: [refusals(failure), failure?.started] }
}

describe('the PRD / PR-FAQ start: refusals are reported and retried alone (7.223.00)', () => {
  beforeEach(() => {
    generateDocument.mockReset()
    generateDocument.mockResolvedValue(STARTED)
  })

  it('reports a refusal of one with its reason, and keeps the other started', async () => {
    refusePrdOnce()
    const { onError, onSuccess, outcome } = await bothSubmitted()

    expect(outcome).toStrictEqual([[['prd', NO_BOARDS]], ['prfaq']])
    expect(onSuccess).not.toHaveBeenCalled()
    expect(onError).toHaveBeenCalledTimes(1)
  })

  it('retries only the refused one, under the title it had beside the other', async () => {
    const { submit, onSuccess } = await afterPrdRefused()

    expect(await submit()).toBeNull()

    expect(requested()).toStrictEqual([['prd', 'Checkout revamp — PRD']])
    expect(onSuccess).toHaveBeenCalledTimes(1)
  })

  it('keeps the paired title on a retry after the person unticks the type that is running', async () => {
    const { result, submit } = await afterPrdRefused()
    act(() => {
      result.current.wizard.setDocConfig((config) => ({ ...config, docTypes: ['prd'] }))
    })

    expect(await submit()).toBeNull()
    expect(requested()).toStrictEqual([['prd', 'Checkout revamp — PRD']])
  })

  it('reports both refusals and retries both when both were refused', async () => {
    generateDocument.mockRejectedValue(new ApiError(400, NO_BOARDS))
    const { submit, outcome } = await bothSubmitted()

    expect(outcome).toStrictEqual([[['prd', NO_BOARDS], ['prfaq', NO_BOARDS]], []])
    generateDocument.mockClear()
    generateDocument.mockResolvedValue(STARTED)
    expect(await submit()).toBeNull()
    expect(new Set(requested().map(([docType]) => docType))).toStrictEqual(new Set(['prd', 'prfaq']))
  })

  it('keeps a network failure (no server reason) as the refusal, and a retry after it works', async () => {
    generateDocument.mockRejectedValueOnce(new TypeError('Failed to fetch'))
    const { submit, onSuccess } = renderStarts(['prd'])

    const failure = await submit()

    expect(refusals(failure)).toStrictEqual([['prd', 'TypeError']])
    expect(await submit()).toBeNull()
    expect(requested()).toStrictEqual([['prd', 'Checkout revamp'], ['prd', 'Checkout revamp']])
    expect(onSuccess).toHaveBeenCalledTimes(1)
  })
})

describe('closing a wizard clears every start\'s refusal (7.223.00)', () => {
  it('resets the remix\'s and the documents\' refusals, so the next opening shows none', async () => {
    generateDocument.mockRejectedValue(new ApiError(400, NO_BOARDS))
    mergeDocuments.mockRejectedValue(new ApiError(400, 'Select at least two documents'))
    const { result, submit } = renderStarts(['prd'])
    await submit()
    // The remix's refusal is what this test reads back from the hook's state, not from the promise.
    const refusalIsReadFromTheHook = (): void => {}
    await act(() => result.current.mutations.mergeMut.mutateAsync().catch(refusalIsReadFromTheHook))
    await waitFor(() => { expect(result.current.mutations.mergeMut.isError).toBe(true) })

    act(() => { result.current.mutations.resetStarts() })

    await waitFor(() => {
      const { docMut, mergeMut } = result.current.mutations
      expect([docMut.error, mergeMut.error]).toStrictEqual([null, null])
    })
  })
})
