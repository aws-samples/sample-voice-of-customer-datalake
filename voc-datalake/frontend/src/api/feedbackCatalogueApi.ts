/**
 * @fileoverview `GET /feedback/catalogue[?dataset=…]` — what every stored field of a dataset means
 * (docs/data-catalogue.md): the feedback item's without a dataset, else a project's record, its documents or its
 * personas, or voc-aggregates' Gold metric, configuration, job or audit rows
 * (`?dataset=projects|documents|personas|aggregates|settings|jobs|audit`, the same shape), normalized by
 * `./feedbackCatalogueSchema`.
 * A catalogue changes only with a deployment, so each is read once per session (a long `staleTime`).
 * @module api/feedbackCatalogueApi
 */
import { fetchApi } from './client'
import { normalizeFeedbackCatalogue } from './feedbackCatalogueSchema'
import type { FeedbackCatalogue } from './feedbackCatalogueSchema'

/** The datasets the route describes (lambda/shared/data_catalogue.py `DATASETS`, after the feedback item's). */
export const CATALOGUE_DATASETS = [
  'feedback', 'projects', 'documents', 'personas', 'aggregates', 'settings', 'jobs', 'audit',
] as const
export type CatalogueDataset = (typeof CATALOGUE_DATASETS)[number]

const FEEDBACK_CATALOGUE_KEY = ['feedback-catalogue'] as const

/** A dataset's cache key: the feedback item's keeps the key it always had. */
export function catalogueKey(dataset: CatalogueDataset): readonly string[] {
  return dataset === 'feedback' ? FEEDBACK_CATALOGUE_KEY : [...FEEDBACK_CATALOGUE_KEY, dataset]
}

/** One hour: the answer is the deployed code's catalogue, never per-user or per-day data. */
export const FEEDBACK_CATALOGUE_STALE_MS = 60 * 60 * 1000

/** The route of a dataset's catalogue: no query for the feedback item's (the route's default). */
export function cataloguePath(dataset: CatalogueDataset): string {
  return dataset === 'feedback' ? '/feedback/catalogue' : `/feedback/catalogue?dataset=${dataset}`
}

export async function getFeedbackCatalogue(dataset: CatalogueDataset = 'feedback'): Promise<FeedbackCatalogue> {
  return normalizeFeedbackCatalogue(await fetchApi<unknown>(cataloguePath(dataset)))
}
