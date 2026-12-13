---
item: 7.584.00
test: voc-datalake/frontend/e2e/tests/workspace-tabs.spec.ts::every tab keeps to its workspace @switched > someone outside A gets not-found at each of A's tabs
digest: 5d08ec156069792003a1d5dea62f3afd69c3410b5605022571d616711600ec0e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's workspace-bounds proof, its step 2: the every-tab walk. In workspace A it opens every tab of the app (e2e/lib/workspaceTabs.json, held to the router), makes the tab's data there and checks workspace B shows none of it, and someone outside A gets "Workspace not found" at each of A's tabs.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspace-tabs.spec.ts -g '(^| )every tab keeps to its workspace @switched someone outside A gets not-found at each of A'"'"'s tabs$'
```

Run on the dev mock of my scratch tree, through the repository's own `scripts/mock-e2e.sh` in its second pass, the
@switched one (a fresh mock and a Vite built with the projects' switch on, each run; its Playwright command this one,
from the repository root, with the mock's ports in `E2E_SITE`/`E2E_API`, and `--reporter=line --retries=0` appended:
no retry; the first pass runs nothing). At train 58's tree 87e705c50b340f4664233ffac52dda7db33f68ae (ad1817090 with the landing fix staged), in a
scratch tree whose files were made equal to it.

## Break

The workspace gate no longer shows its not-found page when the address names a workspace the caller is not a member of
(the gate's `not-found` decision dropped from the not-found check, so it falls through to opening the app); a refusal by
the server still shows it. Mine. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/workspace/WorkspaceGate.tsx
+++ b/voc-datalake/frontend/src/workspace/WorkspaceGate.tsx
@@ -1,1 +1,1 @@
-  if (decision.kind === 'not-found' || server.refusedId !== null || server.unlistedRefused) {
+  if (server.refusedId !== null || server.unlistedRefused) { // voc-eval2 break
```

## Red

```
[1/1] [admin] › tests/workspace-tabs.spec.ts:236:3 › every tab keeps to its workspace @switched › someone outside A gets not-found at each of A's tabs
[admin] › tests/workspace-tabs.spec.ts:236:3 › every tab keeps to its workspace @switched › someone outside A gets not-found at each of A's tabs
  1) [admin] › tests/workspace-tabs.spec.ts:236:3 › every tab keeps to its workspace @switched › someone outside A gets not-found at each of A's tabs 
    Error: Home in A
    expect(locator).toBeVisible() failed
    Expected: visible
    Error: element(s) not found
      250 |       for (const tab of TABS) {
      251 |         await outside.page.goto(site(`/workspace/${a.slug}/${tab.open}`), { waitUntil: 'domcontentloaded' })
    > 252 |         await expect(outside.page.getByRole('heading', { name: TEXT.notFound }), `${tab.name} in A`).toBeVisible()
      253 |       }
      254 |     } finally {
      255 |       await outside.close()
    Error Context: <e2e-out>/switched/artifacts/workspace-tabs-every-tab-k-3e456-t-found-at-each-of-A-s-tabs-admin/error-context.md
    Error Context: <e2e-out>/switched/artifacts/workspace-tabs-every-tab-k-3e456-t-found-at-each-of-A-s-tabs-admin/error-context.md
  1 failed
    [admin] › tests/workspace-tabs.spec.ts:236:3 › every tab keeps to its workspace @switched › someone outside A gets not-found at each of A's tabs 
```

The spec's own assertion failed, shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite, with no retry:

```
[admin] › tests/workspace-tabs.spec.ts:236:3 › every tab keeps to its workspace @switched › someone outside A gets not-found at each of A's tabs
  1 passed (10.8s)
```

```
[admin] › tests/workspace-tabs.spec.ts:236:3 › every tab keeps to its workspace @switched › someone outside A gets not-found at each of A's tabs
  1 passed (11.0s)
```

```
[admin] › tests/workspace-tabs.spec.ts:236:3 › every tab keeps to its workspace @switched › someone outside A gets not-found at each of A's tabs
  1 passed (10.6s)
```

## Reasons

- **tests_item**: the step is the walk's rule for someone outside A: at each of A's tabs, the address under A's slug
  gives "Workspace not found", never the tab.
- **real_path**: it drives the real SPA (the switched Vite build) on the dev mock, the caller made a member of juniper
  only through the mock's own `PUT /__mock/workspaces`; what it asserts is the page the gate draws.
- **fails_on_break**: with the break above it fails at its own `expect(outside.page.getByRole('heading', { name:
  TEXT.notFound }), `${tab.name} in A`).toBeVisible()`, at the first tab.
- **not_tautology**: the expected heading is common.json's text the test names itself; the break changes only the
  gate's line above.
- **stable_3x**: three green runs on the tree as it is (the break restored from a byte copy, compared equal), each on
  a fresh mock and Vite, with no retry.
- **runs_in_gate**: a Playwright test of the mock e2e step's second pass (tagged @switched), named by itself; its skip
  (once, as the admin project) does not fire in the mock run's one admin project.
