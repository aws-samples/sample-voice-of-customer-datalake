/**
 * The lineage's paging: the next request asks for the queue's first 25 ids and carries the rest; the view merges every
 * page's reviews by id (a later answer for an id wins), counts what is left and what the first answer could not name.
 */
import { describe, expect, it } from 'vitest'
import { normalizeDocumentLineage } from '../../../api/sentenceLineageSchema'
import { lineageView, nextLineageRequest } from './useSentenceLineage'

const ids = (count: number) => Array.from({ length: count }, (_, i) => `r${i}`)

function page(answer: Record<string, unknown>, queue: string[]) {
  return { answer: normalizeDocumentLineage(answer), queue }
}

describe('nextLineageRequest', () => {
  it('asks for nothing once the queue is empty', () => {
    expect(nextLineageRequest(page({}, []))).toBeUndefined()
  })

  it('asks for the queue\u2019s first 25 ids and keeps the rest for later', () => {
    const queue = ids(30)
    expect(nextLineageRequest(page({}, queue))).toStrictEqual({ ids: queue.slice(0, 25), later: queue.slice(25) })
  })
})

describe('lineageView', () => {
  it('is null before the first page', () => {
    expect(lineageView([])).toBeNull()
  })

  /** Two pages: the first traces `a` and names `b`, `c` of its 4 pending; the second resolves `b`. */
  function twoPages() {
    const first = page({
      traced_by: 'evidence', reviews: [{ feedback_id: 'a', status: 'unavailable' }],
      pending_ids: ['b', 'c'], pending_count: 4,
    }, ['b', 'c'])
    const second = page({ reviews: [{ feedback_id: 'b', status: 'resolved' }] }, ['c'])
    return lineageView([first, second])
  }

  it('merges the pages\u2019 reviews in the order first traced', () => {
    const view = twoPages()
    expect(view?.ordered.map((review) => review.feedback_id)).toStrictEqual(['a', 'b'])
    expect(view?.reviews.get('b')?.status).toBe('resolved')
  })

  it('counts what is left and what the first answer could not name, keeping the first answer', () => {
    const view = twoPages()
    expect(view?.left).toBe(1)
    // The first answer counted 4 pending but named 2.
    expect(view?.unlisted).toBe(2)
    expect(view?.first.traced_by).toBe('evidence')
  })
})
