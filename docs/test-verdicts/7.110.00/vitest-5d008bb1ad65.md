---
item: 7.110.00
test: voc-datalake/frontend/src/workspace/defaultSlug.test.tsx::the slug default, reserved for new workspaces > is refused by the create form with the reserved slugs' words, and nothing is sent
digest: 70b8e8925c61f8f86d3d6e172ab52dd0a1a7c62d7b06eeeaf820d76fb59b8a2c
verdict: ACCEPT
evaluator: voc-eval/118
author: voc-lead-3h/m0b
sha: 67dc27ecc
tree: eb0ffb2b045b3ed4891a68c4570a27e8539418ef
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

The web app's create check lets `default` through again (`isNewWorkspaceSlug` takes `default` as it did before this
release; written on the function as it is now, which a later item rewrote over the reserved set).

```diff
diff --git a/voc-datalake/frontend/src/workspace/workspacePath.ts b/voc-datalake/frontend/src/workspace/workspacePath.ts
--- a/voc-datalake/frontend/src/workspace/workspacePath.ts
+++ b/voc-datalake/frontend/src/workspace/workspacePath.ts
@@ -49,7 +49,7 @@
 
 /** Whether a new workspace may take `slug` (`RESERVED_WORKSPACE_SLUGS`: `default` too). */
 export function isNewWorkspaceSlug(slug: string): boolean {
-  return SLUG_PATTERN.test(slug) && !RESERVED_WORKSPACE_SLUGS.has(slug)
+  return SLUG_PATTERN.test(slug) && (slug === DEFAULT_WORKSPACE_SLUG || !RESERVED_WORKSPACE_SLUGS.has(slug))
 }
 
 /** Letters NFKD keeps whole, spelled in ASCII before it (so `Straße` → `strasse`, `Zespół` → `zespol`). */
```

## Red

```
     × is refused by the create form with the reserved slugs' words, and nothing is sent 182ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/workspace/defaultSlug.test.tsx > the slug default, reserved for new workspaces > is refused by the create form with the reserved slugs' words, and nothing is sent
Error: expect(element).toHaveAccessibleDescription()
Expected element to have accessible description:
Received:
 ❯ src/workspace/defaultSlug.test.tsx:41:53
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/workspace/defaultSlug.test.tsx > the slug default, reserved for new workspaces > is refused by the create form with the reserved slugs' words, and nothing is sent 180ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
✓ src/workspace/defaultSlug.test.tsx > the slug default, reserved for new workspaces > is refused by the create form with the reserved slugs' words, and nothing is sent 176ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
✓ src/workspace/defaultSlug.test.tsx > the slug default, reserved for new workspaces > is refused by the create form with the reserved slugs' words, and nothing is sent 184ms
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
- **Judged again** by voc-eval/118 on voc-lead's carry of voc-mp-e's 2c58e9248 as 7.215.00 (tree eb0ffb2b, at 67dc27ecc): the suite's vitest.config.ts now starts its workers with --disable-wasm-trap-handler, which moved the digest; the test is unchanged. The same break; the Break, Red and Green above are this run's.
