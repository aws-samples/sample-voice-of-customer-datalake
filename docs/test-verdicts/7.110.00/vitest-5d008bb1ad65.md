---
item: 7.110.00
test: voc-datalake/frontend/src/workspace/defaultSlug.test.tsx::the slug default, reserved for new workspaces > is refused by the create form with the reserved slugs' words, and nothing is sent
digest: 443f78fcae26b465950c0284d3ab338dc5bee4c19cd67f65f4b4f6b4e4a3e1c8
verdict: ACCEPT
evaluator: voc-eval/4
author: voc-lead-3h/m0b
sha: ecce2e15e
tree: 11aa73c7e00332b995d5ba61572a2c2d9731d889
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

From this release no new workspace can take the slug `default`. The create form (the platform console's and the
picker's) refuses it before sending, with the reserved slugs' own words under the field, which now name `default`.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/defaultSlug.test.tsx -t '^the slug default, reserved for new workspaces > is refused by the create form with the reserved slugs'"'"' words, and nothing is sent$'
```

This is the command of the gate program as fixed in 7.111.00. The one before it selected no test on this suite's
vitest (5.1.0). The runs below were made from the root of a scratch tree whose web app files are ecce2e15e's (the
release as committed). The red run is this command exactly; the green runs add `--reporter=verbose`, so that each
shows the test's own passing line. The author's tree was not edited.

## Break

The web app's create check lets `default` through again (`isNewWorkspaceSlug` is `isWorkspaceSlug`, as before this
release).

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

The field is described only by its hint; no reserved-slug error is shown:

```
 ❯ src/workspace/defaultSlug.test.tsx (5 tests | 1 failed | 4 skipped) 173ms
   ❯ the slug default, reserved for new workspaces (3)
     × is refused by the create form with the reserved slugs' words, and nothing is sent 171ms
 FAIL  src/workspace/defaultSlug.test.tsx > the slug default, reserved for new workspaces > is refused by the create form with the reserved slugs' words, and nothing is sent
Error: expect(element).toHaveAccessibleDescription()
Expected element to have accessible description:
  StringMatching /^Use 3 to 40 lowercase letters, digits and hyphens, not starting or ending with a hyphen, and not admin, api, app, default, platform or www\. /
Received:
  The workspace opens at /workspace/<slug>/, which cannot be changed later.
 ❯ src/workspace/defaultSlug.test.tsx:41:53
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
```

## Green

After `workspacePath.ts` was copied back and `cmp` showed it byte-identical to ecce2e15e's blob:

```
 ✓ src/workspace/defaultSlug.test.tsx > the slug default, reserved for new workspaces > is refused by the create form with the reserved slugs' words, and nothing is sent 600ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/workspace/defaultSlug.test.tsx > the slug default, reserved for new workspaces > is refused by the create form with the reserved slugs' words, and nothing is sent 174ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/workspace/defaultSlug.test.tsx > the slug default, reserved for new workspaces > is refused by the create form with the reserved slugs' words, and nothing is sent 173ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** It renders the real create form, types a name and `default`, and submits. It asserts the
  slug field's description starts with the reserved slugs' rule (which names `default`) and that no
  `POST /platform/workspaces` was sent.
- **Real path.** The form, its draft check and the i18n words run as built. Only the API client is faked (the
  network edge, `fetchApiRoutes`), which is also how the "nothing sent" half is observed.
- **Not a tautology.** The rule's text is a literal in the test. Unlike the trial dialog's test, the "nothing sent"
  half can fail: the form sends whenever `workspaceDraftProblems` reports nothing
  (`CreateWorkspaceForm.tsx` `submit`), so with the check reverted it would send.
- **Fails on the break.** With the check reverted the field shows only its hint: line 41.
- **Stable.** Green 3/3 after the restore; Testing Library's own waits, no sleep.
- **Runs in the gate.** `brief` resolved the title; the file holds no skip, `.only` or todo.
