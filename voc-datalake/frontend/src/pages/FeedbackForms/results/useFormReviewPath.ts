/**
 * @fileoverview The path a form's Results open a review at (8.00.00, G215): the review's page with the form named,
 * read from the builder's own address (`/feedback-forms/<id>/results/…`, builder/builderPaths.ts), so an in-app
 * micro-feedback answer opens there too. Outside a saved form's pages (a test's bare render), the plain review path.
 *
 * @module pages/FeedbackForms/results/useFormReviewPath
 */
import { useMatch } from 'react-router-dom'
import { formReviewPath, parseFormsPath } from '../builder/builderPaths'

export function useFormReviewPath(): (feedbackId: string) => string {
  // (the forms pages' own splat: under another route's `*` a segment such as `categories` is no form id)
  const splat = useMatch('/feedback-forms/*')?.params['*']
  const place = splat === undefined ? null : parseFormsPath(splat, '')
  const formId = place?.kind === 'builder' ? place.formId : null
  return (feedbackId) => formReviewPath(feedbackId, formId)
}
