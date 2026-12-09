---
item: 7.488.00
test: voc-datalake/frontend/e2e/tests/radar-workspace-exa.spec.ts::A workspace's own Radar Exa key > deployment-wide the card says nothing of a workspace
digest: cd8202d2871fb0fe3fa0b7e8084e24b629024540fc20585aa52fda0e0e72eac1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 07e3d7e4e
tree: 5f4804ab825faa83421cbbd97a6b4482f40a01e1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's own Radar Exa key (the owner's decision of 2026-12-08, option B, with A as the stopgap): each
workspace's admins store and remove its own key, only its scans use it, and the migration copies the deployment's key
into `default`'s. Before this release a workspace kept no key (its key routes answered 409) and its scans never used
Exa.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/radar-workspace-exa.spec.ts -g '(^| )A workspace'"'"'s own Radar Exa key deployment-wide the card says nothing of a workspace$'
```

Run on the dev mock of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e), through the
repository's own `scripts/mock-e2e.sh` (a fresh mock and Vite each run, no retry): the one test alone (`-g` its title).

## Break

The card says the key is a workspace's own wherever it is shown. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/RadarExaCard.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/RadarExaCard.tsx
@@ -1,1 +1,1 @@
-  const inWorkspace = useCurrentWorkspace() !== null
+  const inWorkspace = true
```

## Red

```
[1/1] [admin] › tests/radar-workspace-exa.spec.ts:120:3 › A workspace's own Radar Exa key › deployment-wide the card says nothing of a workspace
  1) [admin] › tests/radar-workspace-exa.spec.ts:120:3 › A workspace's own Radar Exa key › deployment-wide the card says nothing of a workspace 
    Error: expect(locator).toHaveCount(expected) failed
    Expected: 0
    Received: 1
           - unexpected value "1"
      126 |       const card = page.getByRole('region', { name: TEXT.title })
      127 |       await expect(card.getByLabel(TEXT.keyLabel)).toBeVisible()
    > 128 |       await expect(card.getByText(TEXT.scope, { exact: true })).toHaveCount(0)
      129 |     } finally {
      130 |       expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
      131 |     }
    Error Context: ../../../../../../../tmp/voc-eval2-pw-out/artifacts/radar-workspace-exa-A-work-a94d2-says-nothing-of-a-workspace-admin/error-context.md
    Error Context: ../../../../../../../tmp/voc-eval2-pw-out/artifacts/radar-workspace-exa-A-work-a94d2-says-nothing-of-a-workspace-admin/error-context.md
  1 failed
    [admin] › tests/radar-workspace-exa.spec.ts:120:3 › A workspace's own Radar Exa key › deployment-wide the card says nothing of a workspace 
```

The spec's own assertion failed, shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/radar-workspace-exa.spec.ts:120:3 › A workspace's own Radar Exa key › deployment-wide the card says nothing of a workspace
  1 passed (2.4s)
```

```
[1/1] [admin] › tests/radar-workspace-exa.spec.ts:120:3 › A workspace's own Radar Exa key › deployment-wide the card says nothing of a workspace
  1 passed (2.4s)
```

```
[1/1] [admin] › tests/radar-workspace-exa.spec.ts:120:3 › A workspace's own Radar Exa key › deployment-wide the card says nothing of a workspace
  1 passed (2.4s)
```

## Reasons

- **tests_item**: deployment-wide (the mock's workspaces off) the card shows the key box and says nothing of a workspace.
- **real_path**: the SPA's own Administration → Sources → Radar page and its Exa card (`frontend/src/pages/Settings/RadarExaCard.tsx`) in Chromium, against the dev mock's routes (`mock-radar.js`, each scope's key by its `X-Workspace-Id`), through the page as an admin clicks it.
- **fails_on_break**: with the break above, the test is red at its own `expect` (Red).
- **not_tautology**: the expected words are radar.json's, the header acme's id read from `GET /me/workspaces`.
- **stable_3x**: three green runs, each on a fresh mock and Vite, no retry.
- **runs_in_gate**: a `test` of the spec, in the mock e2e project (`admin`), skipped only off the mock.
