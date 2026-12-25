/**
 * @fileoverview What the rubric's rules share: a rule's verdict, and the small readers of a run's
 * values (rubric.ts, rubric-claims.ts).
 *
 * @module evals/rubric-core
 */

/** A rule's verdict on one run (`R` its id): one that does not apply passes. */
export interface RuleVerdict<R extends string = string> {
  readonly rule: R;
  readonly applies: boolean;
  readonly pass: boolean;
  readonly why: string;
}

/** A rule's result: one that does not apply passes. */
export function result<R extends string>(rule: R, applies: boolean, pass: boolean, why: string): RuleVerdict<R> {
  return { rule, applies, pass: applies ? pass : true, why: applies ? why : 'does not apply' };
}

/** A quotation in the answer (straight or curly quotes; bounded: a quote longer than a review is not one of them). */
export const QUOTED: readonly RegExp[] = [/“([^”]{1,400})”/g, /"([^"]{1,400})"/g];

/** A field of an object (undefined for anything else). */
export const fieldOf = (value: unknown, name: string): unknown => (typeof value === 'object' && value !== null ? Reflect.get(value, name) : undefined);
export const asText = (value: unknown): string => (typeof value === 'string' ? value : '');
