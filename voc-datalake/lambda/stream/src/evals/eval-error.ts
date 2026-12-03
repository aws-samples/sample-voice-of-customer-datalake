/**
 * @fileoverview The eval harness's one error ((B) slice 8): a bad case file, a bad option, an unpriced model, a spent
 * budget or a surface it cannot drive. Its message says which.
 *
 * @module evals/eval-error
 */
export class EvalError extends Error {
  override readonly name = 'EvalError';
}
