/**
 * @fileoverview Shared pieces of the widget specs (feedbackWidget*.test.ts, run on the real widget script through
 * `@test/feedbackWidgetHarness`): a two-option single choice, and a container width set in the widget's realm.
 *
 * @module test/feedbackWidgetFixtures
 */
import { en } from './feedbackWidgetHarness'
import type { Question } from './feedbackWidgetHarness'

/** "Why?" with the options Price and Bugs. */
export const PICK: Question = {
  id: 'q_pick', type: 'single_select', headline: en('Why?'), required: true,
  options: [{ code: 'price', label: en('Price') }, { code: 'bugs', label: en('Bugs') }],
}

/**
 * A `beforeInit` script that makes every container `px` wide (jsdom has no layout), in the widget's realm; it leaves
 * `document.body.__vocWide` to undo it, which `restoreWidth` calls.
 */
export function atWidth(px: number): string {
  return "var widthWas = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'clientWidth'); " +
    `Object.defineProperty(HTMLElement.prototype, 'clientWidth', { configurable: true, get: function () { return ${String(px)}; } }); ` +
    "document.body.__vocWide = function () { if (widthWas) Object.defineProperty(HTMLElement.prototype, 'clientWidth', widthWas); else delete HTMLElement.prototype.clientWidth; };"
}

/** Undo `atWidth` (nothing when it did not run). */
export function restoreWidth(): void {
  const wide: unknown = Reflect.get(document.body, '__vocWide')
  if (typeof wide === 'function') Reflect.apply(wide, undefined, [])
  Reflect.deleteProperty(document.body, '__vocWide')
}
