/**
 * @fileoverview Question fixtures several builder specs share: a one-option single choice and its two-option twin, a Contact info question
 * and a two-by-two matrix. Specs spread them to vary one field (`{ ...WHY_CHOICE, required: false }`).
 *
 * @module pages/FeedbackForms/test/questionFixtures
 */
import type { ChoiceQuestion, ContactQuestion, MatrixQuestion } from '../model/formsV2'

/** `text` as the English text of a field. */
export const en = (text: string) => ({ en: text })

/** "Why?" with one option, Price, shown as a list. */
export const WHY_CHOICE: ChoiceQuestion = {
  id: 'q_reason', type: 'single_select', headline: en('Why?'), required: true,
  options: [{ code: 'price', label: en('Price') }], other: { enabled: false }, none: { enabled: false }, shuffle: 'none', display: 'list',
}

/** "Why?" with two options, Price and Bugs. */
export const PRICE_OR_BUGS: ChoiceQuestion = {
  ...WHY_CHOICE, options: [{ code: 'price', label: en('Price') }, { code: 'bugs', label: en('Bugs') }],
}

/** Contact info asking for a name and a (required) email; the question itself is `required` or not. */
export function contactQuestion(required: boolean): ContactQuestion {
  return {
    id: 'q_contact', type: 'contact_info', headline: en('Where can we reach you?'), required,
    fields: { name: { show: true, required: false }, email: { show: true, required: true }, phone: { show: false, required: false }, company: { show: false, required: false } },
  }
}

/** "How was each phase?": rows Intro and Lab, columns Poor (1) and Good (2). */
export const PHASES_MATRIX: MatrixQuestion = {
  id: 'q_phases', type: 'matrix', headline: en('How was each phase?'), required: true, shuffle_rows: false, display: 'auto',
  rows: [{ code: 'intro', label: en('Intro') }, { code: 'lab', label: en('Lab') }],
  columns: [{ code: 'poor', label: en('Poor'), score: 1 }, { code: 'good', label: en('Good'), score: 2 }],
}
