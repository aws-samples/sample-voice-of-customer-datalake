/**
 * @fileoverview The team's comment calls and a reviewer's calls (docs/document-review.md): each one reaches its
 * encoded route with its body (an anchor only when the comment has one) and answers the parsed thread, share or
 * page; the persona review is an assist job answering what it filed.
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { fetchApi, resetFetchApi, routeFetchApi as route, sentFetchApiBody } from '@test/fetchApiRoutes'
import type { NewComment, ShareSettings } from './documentReviewApi'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { appDocumentCommentsApi, createReviewApi } = await import('./documentReviewApi')
const { fetchApi: clientFetchApi } = await import('./client')

const DOC = '/projects/proj%201/documents/prd_3'
const COMMENT = `${DOC}/comments/c%2F1`
const ANCHOR = { exact: 'Quiet hours', prefix: '', suffix: '', heading: 'Goals' }
const THREAD = { comment_id: 'c/1', text: 'Why only nights?', replies: [] }
const SHARE = {
  share_id: 'sh_1', path: '/review/sh_1', audience: { mode: 'list', domains: ['example.com'], emails: [] },
  created_at: '2026-12-01', created_by_name: 'Ana', expires_at: '2026-12-31', active: true,
}

function threadAnswer(): { thread: typeof THREAD } {
  return { thread: THREAD }
}

beforeEach(() => {
  resetFetchApi()
})

describe('the team’s comments', () => {
  it('lists the threads, the review link and whether the caller may edit', async () => {
    route({ [`GET ${DOC}/comments`]: () => ({ threads: [THREAD], share: SHARE, can_edit: true }) })

    const answer = await appDocumentCommentsApi.list('proj 1', 'prd_3')

    expect(answer.threads.map((t) => t.comment_id)).toStrictEqual(['c/1'])
    expect(answer.share?.audience.domains).toStrictEqual(['example.com'])
    expect(answer.can_edit).toBe(true)
  })

  it.each<[string, NewComment, unknown]>([
    ['with its anchor', { text: 'Why only nights?', anchor: ANCHOR }, { text: 'Why only nights?', anchor: ANCHOR }],
    ['without an anchor', { text: 'Why only nights?', anchor: null }, { text: 'Why only nights?' }],
  ])('creates a thread %s and answers it', async (_label, comment, body) => {
    route({ [`POST ${DOC}/comments`]: threadAnswer })

    const thread = await appDocumentCommentsApi.create('proj 1', 'prd_3', comment)

    expect(sentFetchApiBody(`${DOC}/comments`, 'POST')).toStrictEqual(body)
    expect(thread.text).toBe('Why only nights?')
  })

  it('replies on the encoded thread path', async () => {
    route({ [`POST ${COMMENT}/replies`]: threadAnswer })

    const thread = await appDocumentCommentsApi.reply('proj 1', 'prd_3', 'c/1', 'Because of the crew.')

    expect(sentFetchApiBody(`${COMMENT}/replies`, 'POST')).toStrictEqual({ text: 'Because of the crew.' })
    expect(thread.comment_id).toBe('c/1')
  })

  it.each<['resolve' | 'reopen', string]>([
    ['resolve', `${COMMENT}/resolve`],
    ['reopen', `${COMMENT}/reopen`],
  ])('%s posts without a body and answers the thread', async (action, path) => {
    route({ [`POST ${path}`]: threadAnswer })

    const thread = await appDocumentCommentsApi[action]('proj 1', 'prd_3', 'c/1')

    expect(sentFetchApiBody(path, 'POST')).toBeUndefined()
    expect(thread.status).toBe('open')
  })

  it('deletes a thread', async () => {
    route({ [`DELETE ${COMMENT}`]: () => ({ success: true }) })

    await appDocumentCommentsApi.remove('proj 1', 'prd_3', 'c/1')

    expect(fetchApi).toHaveBeenCalledWith(COMMENT, { method: 'DELETE' })
  })

  it('refuses an answer that carries no thread', async () => {
    route({ [`POST ${COMMENT}/resolve`]: () => ({ thread: { text: 'no id' } }) })

    await expect(appDocumentCommentsApi.resolve('proj 1', 'prd_3', 'c/1')).rejects.toThrow('Unexpected response from the server.')
  })
})

describe('the review link', () => {
  it('creates the link with its settings and answers it', async () => {
    route({ [`POST ${DOC}/share`]: () => ({ share: SHARE }) })
    const settings: ShareSettings = { audience: { mode: 'list', domains: ['example.com'], emails: [] }, expires_in_days: 30 }

    const share = await appDocumentCommentsApi.createShare('proj 1', 'prd_3', settings)

    expect(sentFetchApiBody(`${DOC}/share`, 'POST')).toStrictEqual(settings)
    expect(share?.share_id).toBe('sh_1')
  })

  it('turns the link off', async () => {
    route({ [`DELETE ${DOC}/share`]: () => ({ success: true }) })

    await appDocumentCommentsApi.revokeShare('proj 1', 'prd_3')

    expect(fetchApi).toHaveBeenCalledWith(`${DOC}/share`, { method: 'DELETE' })
  })
})

describe('the persona review', () => {
  const RESULT = { filed: 2, personas: [{ persona_id: 'p_1', name: 'Frequent flyer', ok: true, filed: 2, dropped: 0 }], persona_source: 'company' }

  it.each<[string, readonly string[] | undefined, unknown]>([
    ['the chosen personas', ['p_1'], { persona_ids: ['p_1'] }],
    ['every persona', undefined, {}],
  ])('asks %s and answers what they filed', async (_label, personaIds, body) => {
    route({
      [`POST ${DOC}/persona-review`]: () => ({ success: true, job_id: 'job_p', status: 'pending' }),
      'GET /projects/proj 1/jobs/job_p': () => ({ job_id: 'job_p', status: 'completed', result: RESULT }),
    })

    const result = await appDocumentCommentsApi.personaReview('proj 1', 'prd_3', personaIds)

    expect(sentFetchApiBody(`${DOC}/persona-review`, 'POST')).toStrictEqual(body)
    expect(result).toStrictEqual(RESULT)
  })
})

describe('a reviewer’s calls', () => {
  const reviewApi = createReviewApi(clientFetchApi)

  it('reads the review page on the encoded share path', async () => {
    route({
      'GET /review/sh%201': () => ({
        share: { share_id: 'sh 1', document_type: 'prd', expires_at: '' },
        document: { document_id: 'prd_3', version: 3, title: 'Quiet hours', content: '# Goals' },
        threads: [THREAD, { no: 'id' }],
      }),
    })

    const page = await reviewApi.get('sh 1')

    expect(page.document.title).toBe('Quiet hours')
    expect(page.threads.map((t) => t.comment_id)).toStrictEqual(['c/1'])
    expect(page.viewer).toStrictEqual({ email: '', name: '' })
  })

  it('comments without an anchor', async () => {
    route({ 'POST /review/sh%201/comments': threadAnswer })

    const thread = await reviewApi.comment('sh 1', { text: 'Why only nights?', anchor: null })

    expect(sentFetchApiBody('/review/sh%201/comments', 'POST')).toStrictEqual({ text: 'Why only nights?' })
    expect(thread.comment_id).toBe('c/1')
  })

  it('replies on the encoded thread', async () => {
    route({ 'POST /review/sh%201/comments/c%2F1/replies': threadAnswer })

    const thread = await reviewApi.reply('sh 1', 'c/1', 'Thanks.')

    expect(sentFetchApiBody('/review/sh%201/comments/c%2F1/replies', 'POST')).toStrictEqual({ text: 'Thanks.' })
    expect(thread.text).toBe('Why only nights?')
  })
})
