---
item: 7.110.00
test: voc-datalake/frontend/e2e/tests/workspace-admin.spec.ts::workspace administration > a platform admin cannot create a workspace with the reserved slug default
digest: 3578cbc502f3255ba9f51627cb4b58db86c85407f21c4193a5aca9c85510bd68
verdict: ACCEPT
evaluator: voc-eval/1
author: voc-lead-3h/m0b
sha: a7be22d5c6c5269039f3ce2455c872845e186c19
tree: 7f37ab1af1925dca0a2e94866471522350a4e302
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

From this release no new workspace can take the slug `default`. The web app refuses it before sending, in the
reserved slugs' own words (the slug rule now names `default`), in the platform console's create form; the server and
the dev mock refuse it too.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspace-admin.spec.ts -g '(^| )workspace administration a platform admin cannot create a workspace with the reserved slug default$'
```

Every run below selected this one test the same way, on the dev mock on its own port pair: the mock
(`PORT=3418 node mock-server.js`) and the web app (`npx vite --port 5418 --strictPort`, its API at the mock) started
from `voc-datalake/frontend`, and from `voc-datalake/frontend/e2e`:
`E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<scratch> npx playwright test tests/workspace-admin.spec.ts -g "reserved slug default"`.
Only this e2e folder has its dependencies installed in the author's worktree, so the break was made there. A byte
copy of each broken file was kept, and both files were compared with `cmp` against the staged blobs after the
restore. `git diff --stat` showed nothing new under voc-datalake.

## Break

The web app's create check lets `default` through again (`isNewWorkspaceSlug` is `isWorkspaceSlug`, as before this
release):

```diff
diff --git a/voc-datalake/frontend/src/workspace/workspacePath.ts b/voc-datalake/frontend/src/workspace/workspacePath.ts
--- a/voc-datalake/frontend/src/workspace/workspacePath.ts
+++ b/voc-datalake/frontend/src/workspace/workspacePath.ts
@@ -46,7 +46,7 @@
 
 /** Whether a new workspace may take `slug` (`RESERVED_WORKSPACE_SLUGS`: `default` too). */
 export function isNewWorkspaceSlug(slug: string): boolean {
-  return isWorkspaceSlug(slug) && slug !== DEFAULT_WORKSPACE_SLUG
+  return isWorkspaceSlug(slug)
 }
 
 /** Read the workspace from a pathname (`/workspace/acme/dashboard` → acme). */
```

The test went red twice: once with this diff and with `default` also dropped from the dev mock's `RESERVED_SLUGS`
(`frontend/mock-workspaces.js`, the mock restarted), and once with this diff alone (the mock as staged, restarted).
The mock is not product code under the gate's rule, so the diff above holds only the web app's change. The red below
is the run with this diff alone, which is what a replay applies.

## Red

```
Running 1 test using 1 worker

  ✘  1 [admin] › tests/workspace-admin.spec.ts:468:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default (18.3s)

  1) [admin] › tests/workspace-admin.spec.ts:468:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default

    Error: workspace-admin-11-default-reserved: <scratch>/screens/admin-dark-workspace-admin-11-default-reserved.png

    expect(received).toEqual(expected) // deep equality

    - Expected  - 1
    + Received  + 3

    - Array []
    + Array [
    +   "Error: expect(locator).toHaveAttribute(expected) failed",
    + ]

       at ../lib/fixtures.ts:117

  1 failed
    [admin] › tests/workspace-admin.spec.ts:468:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default
```

The step's first failing assertion is the slug field's `aria-invalid` (`toHaveAttribute`). The spec collects it
through its `assertStep` helper, which reports it at fixtures.ts:117.

## Green

After both files were copied back, `cmp` showed them byte-identical to the staged blobs, and the mock was restarted
fresh:

```
  ✓  1 [admin] › tests/workspace-admin.spec.ts:468:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default (2.4s)

  1 passed (3.0s)
```

```
  ✓  1 [admin] › tests/workspace-admin.spec.ts:468:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default (2.1s)

  1 passed (2.7s)
```

```
  ✓  1 [admin] › tests/workspace-admin.spec.ts:468:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default (2.1s)

  1 passed (2.7s)
```

## Reasons

- **Tests the item.** A platform admin fills the console's create form with `default` and submits it. The test
  asserts what the user sees and what happens: the field is marked invalid, it is described by the reserved slugs'
  rule (a literal that names `default`), focus and the draft stay in the field, no `POST /platform/workspaces` is
  sent, and the platform list holds no `default`.
- **Real path.** The real web build runs in a browser against the dev mock, the e2e suite's mock lane (the spec is
  MOCK ONLY: on a deployment it would create workspaces).
- **Not a tautology.** The rule's text is a literal in the spec. The request count and the platform list are
  observed from the network and the mock, not computed by the code under test.
- **Fails on the break.** With the web check reverted it fails at the field's `aria-invalid`, whether or not the
  mock also lets `default` through.
- **Stable.** Green 3/3 after the restore. Its waits are Playwright's web-first expectations; there is no sleep.
- **Runs in the gate.** `brief` resolved the title. The spec is in the mock list. The step's conditional skip (the
  brief's note) is the mock-only guard, and it did not skip on the mock (1 passed, nothing skipped).
