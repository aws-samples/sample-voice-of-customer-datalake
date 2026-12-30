/**
 * @fileoverview The Report's reads and its one write (7.63.00): the report under the Results filters and a segment,
 * the comparison with other forms, and "Summarize with AI", which asks the summary job for the view (8.00.00: the
 * server reads the view's stored open-text answers itself, with the person's own access, never a text the browser
 * sends) and reads the report again once it is stored.
 *
 * @module pages/FeedbackForms/report/useFormReport
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { feedbackFormsKey } from '../../../api/feedbackFormQueryKeys'
import { feedbackFormsV2Api, summaryFilters } from '../../../api/feedbackFormsV2Api'
import type { ResultsFilters } from '../../../api/feedbackFormsV2Api'

/** The report's queries, under the forms list's prefix (a form's save or delete refreshes them too). */
const reportKey = (formId: string, filters: ResultsFilters, groupBy: string | null) =>
  [...feedbackFormsKey(), formId, 'report', filters, groupBy] as const
const compareKey = (formId: string, filters: ResultsFilters, withIds: readonly string[], by: string | null) =>
  [...feedbackFormsKey(), formId, 'compare', filters, withIds, by] as const

export function useFormReport(formId: string, filters: ResultsFilters, groupBy: string | null) {
  return useQuery({ queryKey: reportKey(formId, filters, groupBy), queryFn: () => feedbackFormsV2Api.getReport(formId, filters, groupBy) })
}

export function useFormComparison(formId: string, filters: ResultsFilters, withIds: readonly string[], by: string | null, enabled: boolean) {
  return useQuery({
    queryKey: compareKey(formId, filters, withIds, by), enabled,
    queryFn: () => feedbackFormsV2Api.compareForms(formId, filters, withIds, by),
  })
}

/**
 * "Summarize with AI" (or "Summarize this view"): resolves to the stored report's id; the report is read again. The
 * server reads real responses only, whatever the view includes: a test response is no feedback item, so a summary that
 * read one could never be shown (the report withholds a summary that read a response its reader cannot see). The
 * summary records the view's filters, how many answers it read and the newest response.
 */
export function useSummarizeReport(formId: string, filters: ResultsFilters) {
  const client = useQueryClient()
  const real: ResultsFilters = { ...filters, includeTest: false }
  return useMutation({
    mutationFn: () => feedbackFormsV2Api.summarizeReport(formId, { filters: summaryFilters(real) }),
    onSuccess: () => client.invalidateQueries({ queryKey: [...feedbackFormsKey(), formId, 'report'] }),
  })
}
