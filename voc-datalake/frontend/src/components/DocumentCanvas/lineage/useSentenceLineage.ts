/**
 * @fileoverview A document's lineage, a page at a time: the first read traces what the route resolves within its
 * bounds, and "Load more" asks for the ids it left pending (`?ids=`, at most `LINEAGE_IDS_PER_REQUEST` a request),
 * then for what that read left, until none is left. Each page carries the queue of ids still to ask for: the ones the
 * route named pending this time first, then the ones not asked yet.
 *
 * @module components/DocumentCanvas/lineage/useSentenceLineage
 */
import { useInfiniteQuery } from '@tanstack/react-query'
import { getDocumentLineage, sentenceLineageKeys } from '../../../api/sentenceLineageApi'
import { LINEAGE_IDS_PER_REQUEST } from '../../../api/sentenceLineageSchema'
import { useConfigStore } from '../../../store/configStore'
import type { DocumentLineage, LineageReview } from '../../../api/sentenceLineageSchema'

/** A page's request: the ids to ask for (none: the first read) and the ones after them. */
interface LineagePageParam {
  readonly ids: readonly string[]
  readonly later: readonly string[]
}

interface LineagePage {
  readonly answer: DocumentLineage
  /** The ids still to ask for after this page. */
  readonly queue: readonly string[]
}

const FIRST_PAGE: LineagePageParam = { ids: [], later: [] }

/** The next page's request, or undefined when nothing is left to ask for. */
export function nextLineageRequest(page: LineagePage): LineagePageParam | undefined {
  if (page.queue.length === 0) return undefined
  return { ids: page.queue.slice(0, LINEAGE_IDS_PER_REQUEST), later: page.queue.slice(LINEAGE_IDS_PER_REQUEST) }
}

/** What the panel shows of the pages read so far. */
export interface LineageView {
  /** The first answer (its sentences, how it is traced). */
  readonly first: DocumentLineage
  /** Every review traced so far, by id. */
  readonly reviews: ReadonlyMap<string, LineageReview>
  /** In the order first traced. */
  readonly ordered: readonly LineageReview[]
  /** The ids that can still be asked for. */
  readonly left: number
  /** Pending ids the first answer counted but could not name (over its list's bound): not reachable from here. */
  readonly unlisted: number
}

export function lineageView(pages: readonly LineagePage[]): LineageView | null {
  const [head] = pages
  if (head === undefined) return null
  const reviews = new Map<string, LineageReview>()
  for (const page of pages) for (const review of page.answer.reviews) reviews.set(review.feedback_id, review)
  const last = pages.at(-1) ?? head
  return {
    first: head.answer,
    reviews,
    ordered: [...reviews.values()],
    left: last.queue.length,
    unlisted: Math.max(0, head.answer.pending_count - head.answer.pending_ids.length),
  }
}

export function useSentenceLineage(projectId: string, documentId: string) {
  const configured = useConfigStore((s) => s.config.apiEndpoint) !== ''
  return useInfiniteQuery({
    queryKey: sentenceLineageKeys.document(projectId, documentId),
    queryFn: async ({ pageParam }): Promise<LineagePage> => {
      const answer = await getDocumentLineage(projectId, documentId, pageParam.ids)
      return { answer, queue: [...answer.pending_ids, ...pageParam.later] }
    },
    initialPageParam: FIRST_PAGE,
    getNextPageParam: nextLineageRequest,
    enabled: configured,
  })
}
