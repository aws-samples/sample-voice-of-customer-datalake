---
item: 7.488.00
test: voc-datalake/frontend/e2e/tests/radar-workspace-exa.spec.ts::A workspace's own Radar Exa key > acme's admin removes it, confirmed, and acme has no key again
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/radar-workspace-exa.spec.ts -g '(^| )A workspace'"'"'s own Radar Exa key acme'"'"'s admin removes it, confirmed, and acme has no key again$'
```

Run on the dev mock of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e), through the
repository's own `scripts/mock-e2e.sh` (a fresh mock and Vite each run, no retry): the one test alone (`-g` its title), on voc-lead's landing fix to the spec (the test now puts acme's key itself first, so it no longer needs the save test before it; not yet staged when judged).

## Break

The card takes every key answer for a key set, a removal too. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/RadarExaCard.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/RadarExaCard.tsx
@@ -1,1 +1,1 @@
-        (old === undefined ? old : { ...old, settings: { ...old.settings, exa_configured: configured } }))
+        (old === undefined ? old : { ...old, settings: { ...old.settings, exa_configured: true } }))
```

## Red

```
[1/1] [admin] › tests/radar-workspace-exa.spec.ts:105:3 › A workspace's own Radar Exa key › acme's admin removes it, confirmed, and acme has no key again
  1) [admin] › tests/radar-workspace-exa.spec.ts:105:3 › A workspace's own Radar Exa key › acme's admin removes it, confirmed, and acme has no key again 
    Error: expect(locator).toBeVisible() failed
    Expected: visible
    Error: element(s) not found
      114 |     await confirm.getByRole('button', { name: TEXT.remove, exact: true }).click()
      115 |     expect((await request).headers()['x-workspace-id']).toBe(workspace)
    > 116 |     await expect(card.getByText(TEXT.notConfigured, { exact: true })).toBeVisible()
      117 |     expect(await exaConfigured(workspace)).toBe(false)
      118 |   })
      119 |
    Error Context: ../../../../../../../tmp/voc-eval2-pw-out/artifacts/radar-workspace-exa-A-work-07a55-d-and-acme-has-no-key-again-admin/error-context.md
    Error Context: ../../../../../../../tmp/voc-eval2-pw-out/artifacts/radar-workspace-exa-A-work-07a55-d-and-acme-has-no-key-again-admin/error-context.md
  1 failed
    [admin] › tests/radar-workspace-exa.spec.ts:105:3 › A workspace's own Radar Exa key › acme's admin removes it, confirmed, and acme has no key again 
```

The spec's own assertion failed, shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/radar-workspace-exa.spec.ts:105:3 › A workspace's own Radar Exa key › acme's admin removes it, confirmed, and acme has no key again
  1 passed (4.4s)
```

```
[1/1] [admin] › tests/radar-workspace-exa.spec.ts:105:3 › A workspace's own Radar Exa key › acme's admin removes it, confirmed, and acme has no key again
  1 passed (4.1s)
```

```
[1/1] [admin] › tests/radar-workspace-exa.spec.ts:105:3 › A workspace's own Radar Exa key › acme's admin removes it, confirmed, and acme has no key again
  1 passed (4.2s)
```

## Reasons

- **tests_item**: Remove key, confirmed, sends acme's DELETE with its `X-Workspace-Id`, the card says Not configured again and acme's `GET /radar` says no key.
- **real_path**: the SPA's own Administration → Sources → Radar page and its Exa card (`frontend/src/pages/Settings/RadarExaCard.tsx`) in Chromium, against the dev mock's routes (`mock-radar.js`, each scope's key by its `X-Workspace-Id`), through the page as an admin clicks it.
- **fails_on_break**: with the break above, the test is red at its own `expect` (Red).
- **not_tautology**: the expected words are radar.json's, the header acme's id read from `GET /me/workspaces`.
- **stable_3x**: three green runs, each on a fresh mock and Vite, no retry.
- **runs_in_gate**: a `test` of the spec, in the mock e2e project (`admin`), skipped only off the mock.
