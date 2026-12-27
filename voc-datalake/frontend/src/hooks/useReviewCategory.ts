/**
 * @fileoverview A review's category as every review view shows it: the configured label (`useDisplayLabels`), or,
 * for a review stored while the AI service was out (`enrichment: 'pending'`, 8.01.00), "Not analysed yet" and why,
 * never "Other": it has no category until the re-enrich pass fills it (docs/processing-pipeline.md).
 *
 * @module hooks/useReviewCategory
 */
import { useCallback } from 'react'
import { useTranslation } from 'react-i18next'
import type { FeedbackItem } from '../api/types'
import { useDisplayLabels } from './useDisplayLabels'

/** What a view shows for a review's category. */
export interface ReviewCategory {
  readonly label: string
  /** The review waits for its enrichment: no category to link to or to filter by yet. */
  readonly pending: boolean
  /** Why, for a pending review (a tooltip or a title). */
  readonly hint?: string
}

/** Whether a review was stored before its enrichment, on a Bedrock outage. */
export function isPendingEnrichment(feedback: Pick<FeedbackItem, 'enrichment'>): boolean {
  return feedback.enrichment === 'pending'
}

export function useReviewCategory(): (feedback: Pick<FeedbackItem, 'category' | 'enrichment'>) => ReviewCategory {
  const labels = useDisplayLabels()
  const { t } = useTranslation('common')
  return useCallback((feedback) => (isPendingEnrichment(feedback)
    ? { label: t('categoryPending'), pending: true, hint: t('categoryPendingHint') }
    : { label: labels.category(feedback.category), pending: false }), [labels, t])
}
