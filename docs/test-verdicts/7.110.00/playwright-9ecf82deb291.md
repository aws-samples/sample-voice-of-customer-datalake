---
item: 7.110.00
test: voc-datalake/frontend/e2e/tests/workspace-admin.spec.ts::workspace administration > a platform admin cannot create a workspace with the reserved slug default
digest: 45fc3ee47903ceeca8fbaca932141af6fbcab0f07bac1329b1cb91a95baff2fc
verdict: ACCEPT
evaluator: voc-eval/5
author: voc-lead-3h/m0b
sha: ecce2e15e
tree: 2e2b44f292fb29116236b070d9512d22cffce962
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

This is a re-evaluation. The step is unchanged, but its spec file was repaired (7.113.00: steps 1, 2, 4 and 6), so
the file's digest moved and the earlier acceptance no longer held.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspace-admin.spec.ts -g '(^| )workspace administration a platform admin cannot create a workspace with the reserved slug default$'
```

Every run below selected this one test the same way, on the dev mock on its own port pair: the mock
(`PORT=3418 node mock-server.js`) and the web app (`npx vite --port 5418 --strictPort`, its API at the mock) started
from `voc-datalake/frontend`, and from `voc-datalake/frontend/e2e`:
`E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<scratch> npx playwright test tests/workspace-admin.spec.ts -g "reserved slug default"`.
The runs used the staged tree 2e2b44f2 in the author's worktree, the one place this e2e folder has its dependencies
installed. A byte copy of each broken file was kept, and both files were compared with `cmp` against the staged
blobs after the restore; `git status` showed no unstaged change after it. Before the break, the whole spec ran on
the same mock: 11 passed.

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
is the run with both changes; the web-only run failed at the same assertion.

## Red

```
Running 1 test using 1 worker
  ✘  1 [admin] › tests/workspace-admin.spec.ts:480:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default (17.4s)
  1) [admin] › tests/workspace-admin.spec.ts:480:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default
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
    [admin] › tests/workspace-admin.spec.ts:480:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default
```

The step's first failing assertion is the slug field's `aria-invalid` (`toHaveAttribute`). The spec collects it
through its `assertStep` helper, which reports it at fixtures.ts:117.

## Green

After both files were copied back, `cmp` showed them byte-identical to the staged blobs, and the mock was restarted
fresh:

```
  ✓  1 [admin] › tests/workspace-admin.spec.ts:480:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default (2.5s)
  1 passed (3.1s)
```

```
  ✓  1 [admin] › tests/workspace-admin.spec.ts:480:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default (2.1s)
  1 passed (2.7s)
```

```
  ✓  1 [admin] › tests/workspace-admin.spec.ts:480:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default (2.3s)
  1 passed (2.8s)
```

## Reasons

- **Tests the item.** A platform admin fills the console's create form with `default` and submits it. The test
  asserts what the user sees and what happens: the field is marked invalid, it is described by the reserved slugs'
  rule (a literal that names `default`), focus and the draft stay in the field, no `POST /platform/workspaces` is
  sent, and the platform list holds no `default`. 7.113.00 changed none of these lines.
- **Real path.** The real web build runs in a browser against the dev mock, the e2e suite's mock lane (the spec is
  MOCK ONLY).
- **Not a tautology.** The rule's text is a literal in the spec. The request count and the platform list are
  observed from the network and the mock, not computed by the code under test.
- **Fails on the break.** With the web check reverted it fails at the field's `aria-invalid`, whether or not the
  mock also lets `default` through.
- **Stable.** Green 3/3 after the restore, and 11/11 in the whole-file run before the break. Its waits are
  Playwright's web-first expectations; there is no sleep.
- **Runs in the gate.** `brief` resolved the title. The spec is in the mock list. Its conditional skip is the
  mock-only guard, and it did not skip on the mock.
