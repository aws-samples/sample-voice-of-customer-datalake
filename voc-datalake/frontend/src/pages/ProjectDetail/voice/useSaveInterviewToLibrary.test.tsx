/**
 * Save to Library for a filed voice interview: nothing without a document, a refusal when the project no longer has
 * it, and a failed upload taking its pending Library item back.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, renderHook } from '@testing-library/react'
import { createQueryWrapper } from '@test/query-client'
import { fakeXhrPerTest } from '@test/fakeXhr'
import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { ApiError } from '../../../lib/errors'
import { isRecord } from '../../../lib/typeGuards'
import { setCurrentWorkspace } from '../../../workspace/currentWorkspace'
import { LINK_UNAVAILABLE_CODE } from '../../../workspace/projectLinks'
import { Q3_ID, libraryItem } from '../../Library/library-fixtures'
import { useSaveInterviewToLibrary } from './useSaveInterviewToLibrary'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
const perWorkspace = { on: false }
vi.mock('../../../runtimeConfig', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../../runtimeConfig')>(),
  isProjectsPerWorkspace: () => perWorkspace.on,
}))

const A = { id: 'ws_a', slug: 'a', name: 'A', role: 'editor' } as const

/** The `project_id` a create's body sent (its JSON text, or the route's parsed body), or null for none. */
function projectIdSent(body: unknown): string | null {
  const parsed: unknown = typeof body === 'string' ? JSON.parse(body) : body
  const value = isRecord(parsed) ? parsed['project_id'] : undefined
  return typeof value === 'string' ? value : null
}

const xhr = fakeXhrPerTest()
const PROJECT = () => ({ project: { project_id: 'proj_1', name: 'P' }, personas: [], documents: [
  { document_id: 'doc_9', document_type: 'persona_interview', title: 'Interview with Ada — 21 Nov', content: '# x' }] })

/** The library's answer to a create: the pending item and its upload. */
const PENDING = () => ({ item: libraryItem({ status: 'pending' }), upload: { url: 'https://s3.example.com/put', headers: {}, expires_in: 900 } })

/** The save of doc_9 started and its upload answered with ``status``: ``saving`` is the save's promise. */
async function saveWithUploadAnswering(status: number): Promise<{ saving: Promise<unknown> }> {
  const uploads = xhr.sent.length
  const { result } = renderHook(() => useSaveInterviewToLibrary('proj_1', 'doc_9'), { wrapper: createQueryWrapper() })
  const saving = act(() => result.current.mutateAsync())
  await vi.waitFor(() => { expect(xhr.sent).toHaveLength(uploads + 1) })
  act(() => { xhr.last().respond(status) })
  return { saving }
}

beforeEach(() => {
  resetFetchApi()
})

afterEach(() => {
  setCurrentWorkspace(null)
  perWorkspace.on = false
})

describe('useSaveInterviewToLibrary', () => {
  it('does nothing without a document, and refuses one the project no longer has', async () => {
    routeFetchApi({ 'GET /projects/proj_1': () => ({ ...PROJECT(), documents: [] }) })
    const none = renderHook(() => useSaveInterviewToLibrary('proj_1', null), { wrapper: createQueryWrapper() })
    const gone = renderHook(() => useSaveInterviewToLibrary('proj_1', 'doc_9'), { wrapper: createQueryWrapper() })
    await act(() => none.result.current.mutateAsync())
    await expect(act(() => gone.result.current.mutateAsync())).rejects.toThrow('not in the project')
    expect(fetchApi.mock.calls.map(([path]) => path)).toStrictEqual(['/projects/proj_1'])
  })

  it('uploads the markdown under a name from its title, and takes the item back when the upload fails', async () => {
    routeFetchApi({
      'GET /projects/proj_1': PROJECT,
      'POST /projects/library': PENDING,
      [`DELETE /projects/library/${Q3_ID}`]: () => ({ success: true, deleted: Q3_ID }),
    })
    const { saving } = await saveWithUploadAnswering(500)
    await expect(saving).rejects.toThrow('The upload failed (500)')
    expect(fetchApi.mock.calls.map(([path, options]) => `${options?.method ?? 'GET'} ${path}`).slice(1)).toStrictEqual([
      'POST /projects/library', `DELETE /projects/library/${Q3_ID}`])
  })

  it('links the project only where projects can be linked, and saves the transcript either way', async () => {
    const linked = []
    for (const [workspace, on] of [[null, false], [A, false], [null, true], [A, true]] as const) {
      resetFetchApi()
      setCurrentWorkspace(workspace)
      perWorkspace.on = on
      routeFetchApi({
        'GET /projects/proj_1': PROJECT,
        'POST /projects/library': PENDING,
        [`POST /projects/library/${Q3_ID}/uploaded`]: () => ({ item: libraryItem() }),
      })
      const { saving } = await saveWithUploadAnswering(200)
      await saving
      const [, options] = fetchApi.mock.calls.find(([path, call]) => path === '/projects/library' && call?.method === 'POST') ?? []
      linked.push(projectIdSent(options?.body))
    }
    // Inside a workspace before the switch the library refuses a link (its 400): the transcript is saved without one.
    expect(linked).toStrictEqual(['proj_1', null, null, 'proj_1'])
  })

  it('saves without the link, and says so, when the library refuses the link in a workspace (its 400)', async () => {
    const sent: Array<string | null> = []
    routeFetchApi({
      'GET /projects/proj_1': PROJECT,
      'POST /projects/library': (body) => {
        const projectId = projectIdSent(body)
        sent.push(projectId)
        // Read by its code, never its words: other words with the code are still the link refusal.
        if (projectId !== null) throw new ApiError(400, 'Any sentence the server says', LINK_UNAVAILABLE_CODE)
        return PENDING()
      },
      [`POST /projects/library/${Q3_ID}/uploaded`]: () => ({ item: libraryItem() }),
    })
    const { saving } = await saveWithUploadAnswering(200)
    expect(await saving).toStrictEqual({ linked: false })
    expect(sent).toStrictEqual(['proj_1', null])
  })

  it('keeps another 400 of the save an error, never retried', async () => {
    await expectRefusedOnce(new ApiError(400, 'This file type cannot be added to the library'))
  })

  it('keeps a 400 with the link refusal\'s words but no code an error (the code decides, not the sentence)', async () => {
    await expectRefusedOnce(new ApiError(400, 'Linking a library item to a project is not available in a workspace yet.'))
  })

  it('keeps the 409 workspace_required an error, never retried (an unlinked save would land in the deployment)', async () => {
    await expectRefusedOnce(new ApiError(409, 'Projects are kept in workspaces on this deployment: open a workspace first.',
      'workspace_required'))
  })
})

/** The save refused with ``refusal`` at its create: the error stands, the create sent once with the link. */
async function expectRefusedOnce(refusal: ApiError): Promise<void> {
  const sent: Array<string | null> = []
  routeFetchApi({
    'GET /projects/proj_1': PROJECT,
    'POST /projects/library': (body) => {
      sent.push(projectIdSent(body))
      throw refusal
    },
  })
  const { result } = renderHook(() => useSaveInterviewToLibrary('proj_1', 'doc_9'), { wrapper: createQueryWrapper() })
  await expect(act(() => result.current.mutateAsync())).rejects.toThrow(refusal.message)
  expect(sent).toStrictEqual(['proj_1'])
}
