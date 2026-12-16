---
item: 7.570.00
test: voc-datalake/frontend/e2e/tests/workspaces.spec.ts::workspaces > a deployment moved into default > Source policies keeps the retention windows with their own Save, the profiles default's
digest: f44800e87f69352325c7390b52444afc6d232bae041ee1edefe2c7ec81f9872c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---
## Item

The route split's Sources item (7.570.00, voc-mp-g; docs/multi-workspace.md (e4)): once the deployment has moved into its default workspace, Administration's Source policies shows the platform's retention windows, with a Save of their own, and the erasure panels; the source profiles are default's, so the section says so and links to default's settings, with no profiles editor.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspaces.spec.ts -g '(^| )workspaces a deployment moved into default Source policies keeps the retention windows with their own Save, the profiles default'"'"'s$'
```

Run on the dev mock of my scratch tree, through the repository's own `scripts/mock-e2e.sh` (a fresh mock and Vite each
run; its Playwright command this one, from the repository root, with the mock's ports in `E2E_SITE`/`E2E_API`, and
`--reporter=line --retries=0` appended: no retry; the switched pass runs nothing). At train 54's 25bdf7c73 (voc-mp-work's
HEAD), in a scratch tree whose files were made equal to it.

## Break

Once moved, Source policies shows the deployment's profiles editor again (`SourcesManager`) instead of the moved view (`MovedSourcePolicies`); the moved notice above it stays. Mine. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/DataGovernanceSections.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/DataGovernanceSections.tsx
@@ -59,1 +59,1 @@
-          <ConfigScopeContext.Provider value="deployment"><MovedSourcePolicies erasureId={erasureId} /></ConfigScopeContext.Provider>
+          <ConfigScopeContext.Provider value="deployment"><SourcesManager erasureId={erasureId} /></ConfigScopeContext.Provider> {/* voc-eval2 break */}
```

## Red

```
[1/1] [admin] › tests/workspaces.spec.ts:231:5 › workspaces › a deployment moved into default › Source policies keeps the retention windows with their own Save, the profiles default's
  1) [admin] › tests/workspaces.spec.ts:231:5 › workspaces › a deployment moved into default › Source policies keeps the retention windows with their own Save, the profiles default's 
    Error: workspaces-07-moved-source-policies: <e2e-out>/screens/admin-dark-workspaces-07-moved-source-policies.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(locator).toBeVisible() failed",
    + ]
  1 failed
    [admin] › tests/workspaces.spec.ts:231:5 › workspaces › a deployment moved into default › Source policies keeps the retention windows with their own Save, the profiles default's 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/workspaces.spec.ts:231:5 › workspaces › a deployment moved into default › Source policies keeps the retention windows with their own Save, the profiles default's
  1 passed (3.3s)
```

```
[1/1] [admin] › tests/workspaces.spec.ts:231:5 › workspaces › a deployment moved into default › Source policies keeps the retention windows with their own Save, the profiles default's
  1 passed (3.3s)
```

```
[1/1] [admin] › tests/workspaces.spec.ts:231:5 › workspaces › a deployment moved into default › Source policies keeps the retention windows with their own Save, the profiles default's
  1 passed (3.3s)
```

## Reasons

- **tests_item**: the spec's step is the item's rule for Source policies after the move: the retention windows show, loaded, with their own add field; the profiles are default's (the line and its link to default's settings, and no profiles editor); the erasure panels stay.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock's fictional workspaces, with the
  mock set to a moved deployment (`PUT /__mock/workspaces` `moved: true`, checked by the describe's `beforeAll`), driven
  through the page; what it asserts is the app's own (its picker, its notice and link, its switch, its request headers).
- **fails_on_break**: with the break above the spec fails at one of its own assertions on the moved view (shown under Red), the moved notice's link being kept.
- **not_tautology**: the names, ids and sentences are the spec's literals and the mock's seed; the break changes only
  the product line above.
- **stable_3x**: three green runs with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock; the mock run's one project is admin, so its skip (Source policies are a platform administrator's: every role but admin) does not fire.
- **Judged again** by voc-eval2/1 on tree a3204a8a at f2bcc5d58 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
