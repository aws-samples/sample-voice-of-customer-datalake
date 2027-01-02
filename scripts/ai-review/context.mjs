/**
 * What the pull request AI review gets to see beyond the diff, and how hard it looks: all read from git objects of the
 * fetched pull request, nothing checked out or run.
 *
 *   - riskTier: quick (documentation only), standard, or deep (the review itself, CI, the git hooks and the gates that
 *     enforce the tenets, TENETS.md and REVIEW.md, IAM and stacks, the AI-writing guard, and in the Lambdas the data
 *     deletion, auth and access-check code), from the changed paths, never from the author.
 *   - reviewRange: review only the commits since the last review when that is a clean extension of what was reviewed;
 *     otherwise (history rewritten, base merged in) the whole diff again.
 *   - contextFiles: the current text of the changed files and of the repository files the change names by path, within
 *     a character budget, so a finding can be checked against the code instead of guessed from the diff.
 */
import { REVIEW_PATHSPEC } from './lib.mjs'

/** Paths whose change gets the deep review. Prefixes end with `/`; the rest match the whole path. */
const DEEP_PATHS = Object.freeze([
  '.github/', 'tools/ai-review-ci/', 'scripts/ai-review/', 'scripts/pr-checks/', 'scripts/git-hooks/', '.kiro/agents/',
  'voc-datalake/lib/stacks/', 'TENETS.md', 'REVIEW.md', 'voc-datalake/lambda/shared/ai_writing.py',
  // The gates that enforce the tenets: weakening one is as sensitive as the change it would let through.
  'scripts/validate.sh', 'scripts/validate-affected.sh', 'voc-datalake/lib/fixed-cost-guard.test.ts',
  'voc-datalake/lib/test-support/fixed-cost-rules.ts', 'voc-datalake/lib/customer-data-deletes.test.ts',
  'voc-datalake/lib/utils/audit-row-guard.ts', 'voc-datalake/lambda/api/test/test_route_admin_gates.py',
])
/**
 * Data deletion, authentication and access-check code, wherever it lives in the Lambdas, by file name: `auth/`,
 * `*auth*` (OAuth, authorizers), `*_access` (project, category, board access checks), the MCP token stores, and
 * `*retention*` / `*erasure*` / `*delete*`. Errs towards deep: a false match costs only a larger budget.
 */
const DEEP_LAMBDA = /^voc-datalake\/lambda\/(?:.*\/)?(?:auth\/|[^/]*(?:retention|erasure|delete|auth|_access\b|mcp_[^/]*tokens?\b))/i
/** The exact files in DEEP_PATHS (no trailing `/`): context.test.mjs checks each still exists, so a rename fails. */
export const DEEP_FILES = Object.freeze(DEEP_PATHS.filter((p) => !p.endsWith('/')))
export const DEEP_PREFIXES = Object.freeze(DEEP_PATHS.filter((p) => p.endsWith('/')))
/** Documentation that is NOT quick: it changes what the reviewers and contributors are held to. */
const POLICY_DOCS = Object.freeze(['TENETS.md', 'REVIEW.md', 'CONTRIBUTING.md'])

const isDeep = (path) => DEEP_PATHS.some((p) => (p.endsWith('/') ? path.startsWith(p) : path === p)) || DEEP_LAMBDA.test(path)
const isDoc = (path) => !POLICY_DOCS.includes(path) && !path.startsWith('.kiro/')
  && (path.endsWith('.md') || path.startsWith('docs/') || path === 'LICENSE')

/** `{tier, sensitive}`: deep when any path is sensitive (listed in `sensitive`), quick when every path is docs. */
export function riskTier(paths) {
  const sensitive = paths.filter(isDeep)
  if (sensitive.length > 0) return { tier: 'deep', sensitive }
  if (paths.length > 0 && paths.every(isDoc)) return { tier: 'quick', sensitive: [] }
  return { tier: 'standard', sensitive: [] }
}

/** The output budget and context of each tier. Quick reviews are short; deep ones read more and may answer longer. */
export const TIERS = Object.freeze({
  // Quick keeps the standard context: checking that a doc tells the truth needs the code it describes.
  quick: Object.freeze({ maxTokens: 8_000, maxContinuations: 1, contextChars: 80_000 }),
  standard: Object.freeze({ maxTokens: 24_000, maxContinuations: 2, contextChars: 80_000 }),
  deep: Object.freeze({ maxTokens: 32_000, maxContinuations: 2, contextChars: 150_000 }),
})

/**
 * Said to the model, after the CI preamble. Fixed text only: the paths that made a review deep come from the pull
 * request, so they go in the USER message (depthBlock), never in the system prompt.
 */
export function tierNote({ tier }) {
  if (tier === 'quick') return '## Depth: quick\n\nThis change touches documentation only. Keep the review short: check that what it says is true of the files you are shown, and do not invent work.\n\n'
  if (tier === 'deep') {
    return '## Depth: deep\n\nThis change touches sensitive paths, listed in <depth> as data: the review itself, CI and the gates, permissions, stacks, data deletion, authentication or the AI-writing guard. Review those files with extra care: trust boundaries, least privilege, what runs with which credentials, and what a mistake would delete or expose.\n\n'
  }
  return ''
}

/** The user-message block naming the sensitive paths of a deep review, or null. */
export function depthBlock({ tier, sensitive }) {
  if (tier !== 'deep') return null
  return { tag: 'depth', body: `deep, because of: ${sensitive.slice(0, 12).join(', ')}${sensitive.length > 12 ? ', …' : ''}` }
}

/** `git`'s output, or an Error when it returned null: a list the review needs whole is never read as empty. */
function whole(git, root, args) {
  const out = git(root, args)
  if (out === null || out === undefined) throw new Error(`git ${args.slice(0, 2).join(' ')} failed: the list could not be read`)
  return out
}

/** Changed paths between `base` and `head`, review pathspec applied. Throws when git cannot list them. */
export function changedPaths(git, root, base, head) {
  return whole(git, root, ['diff', '--name-only', base, head, '--', ...REVIEW_PATHSPEC]).split('\n').filter(Boolean)
}

/**
 * `{mode: 'incremental', from}` when `previousSha` is an ancestor of `head` AND the pull request still forks from the
 * base where it did (no rebase, no base merged in), so the commits since it are exactly the author's new work.
 * Otherwise `{mode: 'full', reason}`.
 */
export function reviewRange(git, root, { previousSha, base, head }) {
  if (!previousSha) return { mode: 'full', reason: 'first review' }
  if (git(root, ['cat-file', '-e', `${previousSha}^{commit}`]) === null) return { mode: 'full', reason: `the last reviewed commit ${previousSha.slice(0, 12)} is no longer in the history (rewritten)` }
  if (git(root, ['merge-base', '--is-ancestor', previousSha, head]) === null) return { mode: 'full', reason: `the history was rewritten since ${previousSha.slice(0, 12)}` }
  const forkNow = git(root, ['merge-base', base, head])?.trim()
  const forkThen = git(root, ['merge-base', base, previousSha])?.trim()
  if (!forkNow || forkNow !== forkThen) return { mode: 'full', reason: 'the base branch was merged in since the last review' }
  return { mode: 'incremental', from: previousSha }
}

// A repository path as docs and diffs write it: at least one directory and a file extension.
const PATH_IN_TEXT = /(?:^|[\s`'"(\[<:=])((?:[\w.-]+\/)+[\w.-]+\.[A-Za-z0-9]{1,8})(?=$|[\s`'")\]>:,;#])/gm
const MAX_REFERENCED = 25

/** Repository paths named in `text`, resolved against `tree` (exact, else a unique path ending with it). */
export function referencedPaths(text, tree) {
  const resolve = (name) => {
    if (tree.has(name)) return name
    const tails = [...tree].filter((candidate) => candidate.endsWith(`/${name}`))
    return tails.length === 1 ? tails[0] : null
  }
  const found = []
  for (const match of String(text).matchAll(PATH_IN_TEXT)) {
    const name = match[1].replace(/^\.\//, '')
    // A diff header writes `a/<path>` and `b/<path>`: try the name as written first, then without that prefix.
    const path = resolve(name) ?? (/^[ab]\//.test(name) ? resolve(name.slice(2)) : null)
    if (path !== null && !found.includes(path)) found.push(path)
    if (found.length >= MAX_REFERENCED) break
  }
  return found
}

const MAX_FILE_CHARS = 40_000

// The empty tree of a SHA-1 repository (GitHub's): a diff from it lists every file at `head`, and unlike `ls-tree` a
// diff takes the review pathspec's exclude (`:!`) entries.
const EMPTY_TREE = '4b825dc642cb6eb9a060e54bf8d69288fbee4904'

/**
 * `{text, included, skipped}`: the head version of `paths` (changed files first, then referenced ones), each clipped to
 * MAX_FILE_CHARS, until `maxChars` is spent. Only paths the review pathspec allows (no secrets, lockfiles, builds,
 * translations or images) and no binary content.
 */
export function contextFiles(git, root, head, { changed, referenced, maxChars }) {
  const allowed = new Set(whole(git, root, ['diff', '--name-only', '--no-renames', EMPTY_TREE, head, '--', ...REVIEW_PATHSPEC]).split('\n').filter(Boolean))
  const included = []
  const skipped = []
  const parts = []
  let budget = maxChars
  for (const path of [...new Set([...changed, ...referenced])]) {
    if (!allowed.has(path)) continue
    const content = git(root, ['show', `${head}:${path}`])
    if (content === null || content.includes('\u0000')) continue
    const body = content.length > MAX_FILE_CHARS ? `${content.slice(0, MAX_FILE_CHARS)}\n[cut: ${content.length - MAX_FILE_CHARS} more characters]` : content
    const part = `===== ${path} =====\n${body.trimEnd()}\n`
    if (part.length > budget) { skipped.push(path); continue }
    parts.push(part)
    included.push(path)
    budget -= part.length
  }
  return { text: parts.join('\n'), included, skipped }
}
