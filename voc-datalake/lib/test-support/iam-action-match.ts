/**
 * Test support: whether an IAM action pattern covers an action, as IAM reads it (`*` any run of characters, `?` one,
 * case-insensitive: `bedrock:invokemodel` is `bedrock:InvokeModel`). iam-statements.ts `globMatches` is the same glob,
 * case-sensitive, for ARNs and StringLike values; this is its action reading, kept apart so the suites that import that
 * file are unchanged.
 */

/** Whether the action `pattern` (`bedrock:*`, `bedrock:Invoke?odel`, `*`) covers `action`. */
export function actionCovers(pattern: string, action: string): boolean {
  const escaped = pattern.replace(/[.+^${}()|[\]\\]/g, '\\$&').replaceAll('*', '.*').replaceAll('?', '.');
  return new RegExp(`^${escaped}$`, 'i').test(action);
}
