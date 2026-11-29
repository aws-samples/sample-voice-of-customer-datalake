---
item: 7.110.00
test: voc-datalake/frontend/e2e/tests/workspace-admin.spec.ts::workspace administration > a platform admin cannot create a workspace with the reserved slug default
digest: 59995c2430c72c72ae0abaa0f2b4af798ff7a57594c112d9e3a53f8737aa48c0
verdict: ACCEPT
evaluator: voc-eval/28
author: voc-lead-3h/m0b
sha: a7c576ec6
tree: 494f2e2d9e177662c6fa071d17f95638178eb611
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

The web app's create check lets `default` through again (`isNewWorkspaceSlug` is `isWorkspaceSlug`, as before
7.110.00), the mock as staged:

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

## Red

```
  ✘  1 [admin] › tests/workspace-admin.spec.ts:480:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default (17.3s)
    Error: workspace-admin-11-default-reserved: <scratch>/screens/admin-dark-workspace-admin-11-default-reserved.png
    +   "Error: expect(locator).toHaveAttribute(expected) failed",
  1 failed
```

The step's first failing assertion is the slug field's `aria-invalid` (`toHaveAttribute`), which the spec collects
through its `assertStep` helper.

## Green

After `workspacePath.ts` was copied back and `cmp` showed it byte-identical to the staged blob:

```
  ✓  1 [admin] › tests/workspace-admin.spec.ts:480:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default (2.1s)
  1 passed (2.6s)
```

```
  ✓  1 [admin] › tests/workspace-admin.spec.ts:480:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default (2.0s)
  1 passed (2.5s)
```

```
  ✓  1 [admin] › tests/workspace-admin.spec.ts:480:3 › workspace administration › a platform admin cannot create a workspace with the reserved slug default (2.0s)
  1 passed (2.5s)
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
