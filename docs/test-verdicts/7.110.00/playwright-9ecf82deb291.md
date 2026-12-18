---
item: 7.110.00
test: voc-datalake/frontend/e2e/tests/workspace-admin.spec.ts::workspace administration > a platform admin cannot create a workspace with the reserved slug default
digest: 2698316bf8109910f703adaef12be04d2eb567a77696faa902d15da835b6ef5a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-lead-3h/m0b
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---
## Item

From release 7.110.00 no new workspace can take the slug `default`. The web app refuses it before sending, in the
reserved slugs' own words (the slug rule names `default`), in the platform console's create form; the server and the
dev mock refuse it too.

This is a re-evaluation. The test is unchanged, but its digest moved with `e2e/lib/env.ts`, which gained the PII
default's spec in `MOCK_SPEC_NAMES`.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspace-admin.spec.ts -g '(^| )workspace administration a platform admin cannot create a workspace with the reserved slug default$'
```

Every run below selected this one test the same way, on the dev mock on its own port pair: the mock
(`PORT=3418 node mock-server.js`) and the web app (`npx vite --port 5418 --strictPort`, its API at the mock) started
from `voc-datalake/frontend`, and from `voc-datalake/frontend/e2e`:
`E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<scratch> npx playwright test tests/workspace-admin.spec.ts -g "reserved slug default"`.
The runs used the staged tree d71d245a (on 431b352de) in the author's worktree, the one place with this e2e folder's
dependencies installed. A byte copy of the broken file was kept, and the file was compared with `cmp` against the
staged blob after the restore. It went green once before the break.

## Break

The web app's create check lets `default` through again: the new-workspace rule refuses only the platform slugs, as `isWorkspaceSlug` does (the rule is written with `RESERVED_WORKSPACE_SLUGS` since the 7.162.00 carry, so the earlier break's text no longer exists), in the scratch tree:.

```diff
diff --git a/voc-datalake/frontend/src/workspace/workspacePath.ts b/voc-datalake/frontend/src/workspace/workspacePath.ts
--- a/voc-datalake/frontend/src/workspace/workspacePath.ts
+++ b/voc-datalake/frontend/src/workspace/workspacePath.ts
@@ -49,7 +49,7 @@
 
 /** Whether a new workspace may take `slug` (`RESERVED_WORKSPACE_SLUGS`: `default` too). */
 export function isNewWorkspaceSlug(slug: string): boolean {
-  return SLUG_PATTERN.test(slug) && !RESERVED_WORKSPACE_SLUGS.has(slug)
+  return SLUG_PATTERN.test(slug) && !PLATFORM_SLUGS.has(slug)
 }
 
 /** Letters NFKD keeps whole, spelled in ASCII before it (so `Straße` → `strasse`, `Zespół` → `zespol`). */
```

## Red

```
[1/1] [admin] › tests/workspace-admin.spec.ts:513:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default
  1) [admin] › tests/workspace-admin.spec.ts:513:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default
    Error: workspace-admin-11-default-reserved: <out>/red/screens/admin-dark-workspace-admin-11-default-reserved.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(locator).toHaveAttribute(expected) failed",
    + ]
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
  1 failed
    [admin] › tests/workspace-admin.spec.ts:513:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default
```

## Green

After `workspacePath.ts` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/workspace-admin.spec.ts:513:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default
  1 passed (3.4s)
```

```
[1/1] [admin] › tests/workspace-admin.spec.ts:513:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default
  1 passed (4.9s)
```

```
[1/1] [admin] › tests/workspace-admin.spec.ts:513:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default
  1 passed (3.7s)
```

## Reasons

- **Tests the item.** A platform admin submits the console's create form with `default`. The test asserts the field is
  marked invalid, described by the reserved slugs' rule (a literal naming `default`), keeps focus and the draft, sends
  no `POST /platform/workspaces`, and the platform list holds no `default`.
- **Real path.** The real web build in a browser against the dev mock, the e2e suite's mock lane.
- **Not a tautology.** The rule's text is a literal; the request count and the list are observed from the network and
  the mock.
- **Fails on the break.** With the web check reverted it fails at the field's `aria-invalid`.
- **Stable.** Green 3/3; Playwright's web-first expectations, no sleep.
- **Runs in the gate.** `brief` resolved the title; the spec is in the mock list; its mock-only guard did not skip.
- **Judged again** by voc-eval/28 on 7.133.00's committed tree (494f2e2d; its digest moved with e2e/lib/env.ts, where retention-windows joined MOCK_SPEC_NAMES): the same break, the web app's check, red at the slug field's aria-invalid, then green 3/3 (3.1, 2.2, 2.1 s) on the dev mock 3418/5418.
- **Judged again** by voc-eval/53 on voc-lead's carry of 7.162.00 (tree f7237da3, recorded at 9254e55a0): the spec and workspacePath.ts both changed with 7.162.00, so the digest moved. The rule is the same, written now as `SLUG_PATTERN.test(slug) && !RESERVED_WORKSPACE_SLUGS.has(slug)`, and the break was the same rule in that form (the reserved check dropped: `return SLUG_PATTERN.test(slug)`). It was red at the slug field's attribute check, then green 3/3 (2.2, 2.0, 2.1 s; totals 2.7, 2.5, 2.6 s), with the brief's exact mock commands and a fresh mock each run.
- **Judged again** by voc-eval/67 on voc-lead's carry of 7.170.00 (tree 804db9ff, at 521b43e37; the spec or a file it imports moved, so its digest did): the same break, red at toHaveAttribute (17.3s), then green 3/3 (2.2 s, 1.9 s, 2.0 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks. The Break above is that run's.
- **Judged again** by voc-eval/88 on voc-lead's carry of 7.158.00 as 7.182.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 3b498d62, at b8936e74e; the spec or a file it imports moved, so its digest did): the same break, red at toHaveAttribute (18.2s), then green 3/3 (2.2 s, 2.0 s, 2.0 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/95 on voc-lead's carry of 7.188.00 onto 7.186.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 1932f7f5, at a6f0f548a; the spec or a file it imports moved, so its digest did): the same break, red at toHaveAttribute (18.2s), then green 3/3 (2.5 s, 2.1 s, 2.1 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 881b4473, at c86d8cde6; the spec or a file it imports moved, so its digest did): the same break, red at toHaveAttribute (19.6s), then green 3/3 (3.0 s, 2.1 s, 2.1 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/113 on voc-lead's carry of 7.177.00 as 7.212.00 (env.ts's MOCK_SPEC_NAMES gains knowledge-reject; tree bf2cfac6, at 560b1667f; the spec or a file it imports moved, so its digest did): the same break, red at toHaveAttribute (18.1s), then green 3/3 (2.3 s, 2.1 s, 2.0 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/123 on voc-lead's carry of voc-mp-e's 9f776afc6 as 7.217.01 (MOCK_SPEC_NAMES moved out of env.ts into e2e/lib/mock-specs.ts, which no digest reads; env.ts changed once, so the spec's digest did; tree 862d772b, at e60e59184): the same break, red at toHaveAttribute (18.6s), then green 3/3 (2.1s, 2.0s, 4.3s), with the brief's mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00's first commit (at 227b080bb, tree fac0c80e): train 7.614.00's first commit edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00's first commit (at 227b080bb, tree fac0c80e): train 7.614.00's first commit edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold. Recorded again at 83d086ada with voc-mp-d's 3a7aede7a and b94df5d6a in the tree (the e2e's shared signInAsMockCaller and the jscpd helpers moved its digest; both test-only, pre-judged GO): the same break.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
