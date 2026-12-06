---
item: 7.339.00
test: voc-datalake/frontend/e2e/tests/radar-workspace-brands.spec.ts::Radar brands in a workspace: a source names only its own list > a CSS-selector scraper saved in acme names Rival Co. from acme's own list
digest: 85aa65e5d7ef848f79d8bc95000f7cf87439593180c92fb52bea1c0fd6980a62
verdict: ACCEPT
evaluator: voc-eval/237
author: voc-mp-h
sha: 6d33ae44c
tree: 55c13f16b1ed15c6dbebf2533a0fc009ef938a83
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Radar's brand claims R3a: in a workspace, a scraper, an app connector or review page, or a CSV/JSON upload may name a
Radar brand only from the workspace's own brand list. In the scraper editor inside a workspace, the Radar brand picker
lists that workspace's own brands, and a scraper saved there names one of them.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/radar-workspace-brands.spec.ts -g '(^| )Radar brands in a workspace: a source names only its own list a CSS-selector scraper saved in acme names Rival Co\. from acme'"'"'s own list$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` was made equal to train 8's frozen tip (the `tree` above),
through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), its Playwright command
narrowed by `-g` to this test (`a CSS-selector scraper saved in acme names Rival Co`), `--retries=0`, one worker, from the scratch tree's `e2e` folder. The author's
tree was not edited; the servers were stopped after each run.

## Break

The web app reads the Radar brand list in the deployment's scope even inside a workspace (`radarApi.getBrands` with
no `X-Workspace-Id`), so the workspace's own list never reaches the scraper editor's picker.

```diff
diff --git a/voc-datalake/frontend/src/api/radarApi.ts b/voc-datalake/frontend/src/api/radarApi.ts
--- a/voc-datalake/frontend/src/api/radarApi.ts
+++ b/voc-datalake/frontend/src/api/radarApi.ts
@@ -70,7 +70,7 @@
     normalizeRadarReviews(await fetchApi<unknown>(`${brandPath(brand)}/reviews?${reviewsQuery(days, filter, cursor)}`)),
 
   /** The effective brands (the list, then legacy source-profile brands), each with its origin. */
-  getBrands: async (): Promise<RadarBrandEntry[]> => normalizeRadarBrands(await fetchApi<unknown>('/radar/brands')),
+  getBrands: async (): Promise<RadarBrandEntry[]> => normalizeRadarBrands(await fetchApi<unknown>('/radar/brands', undefined, 'deployment')),
 
   /** Replace the whole brand list (admin). Removing a brand keeps its stored reviews and releases. */
   saveBrands: async (brands: readonly RadarBrandInput[]): Promise<RadarBrandEntry[]> =>
```

## Red

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:126:3 › Radar brands in a workspace: a source names only its own list › a CSS-selector scraper saved in acme names Rival Co. from acme's own list
  1) [admin] › tests/radar-workspace-brands.spec.ts:126:3 › Radar brands in a workspace: a source names only its own list › a CSS-selector scraper saved in acme names Rival Co. from acme's own list
    Error: expect(locator).toHaveCount(expected) failed
    Locator:  getByRole('dialog', { name: 'New Scraper', exact: true }).getByLabel('Radar brand', { exact: true }).locator('option').filter({ hasText: 'Rival Co.' })
    Expected: 1
    Received: 0
    Timeout:  15000ms
      - Expect "toHaveCount" getByRole('dialog', { name: 'New Scraper', exact: true }).getByLabel('Radar brand', { exact: true }).locator('option').filter({ hasText: 'Rival Co.' }) with timeout 15000ms
      - waiting for getByRole('dialog', { name: 'New Scraper', exact: true }).getByLabel('Radar brand', { exact: true }).locator('option').filter({ hasText: 'Rival Co.' })
           - unexpected value "0"
      141 |     const brand = editor.getByLabel(TEXT.brand, { exact: true })
      142 |     // Acme's list alone: Rival Co., never the deployment's Globex.
```

The spec's own assertion failed, shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:126:3 › Radar brands in a workspace: a source names only its own list › a CSS-selector scraper saved in acme names Rival Co. from acme's own list
  1 passed (4.9s)
```

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:126:3 › Radar brands in a workspace: a source names only its own list › a CSS-selector scraper saved in acme names Rival Co. from acme's own list
  1 passed (4.8s)
```

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:126:3 › Radar brands in a workspace: a source names only its own list › a CSS-selector scraper saved in acme names Rival Co. from acme's own list
  1 passed (4.8s)
```

## Reasons

- **tests_item**: the spec drives the item's own flow inside workspace acme, through its pickers and dialogs.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock, which keeps a brand list per
  workspace as the API does; the workspace entered through its picker.
- **fails_on_break**: with the break above, the spec fails at its own assertion.
- **not_tautology**: the brands, the workspace and the scraper are the spec's literals and the mock's seed.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock.
- **Re-recorded** by voc-eval/237 on voc-lead's train 8 (at 6d33ae44c): 7.365.00's carry changed the spec, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the files as they are now.
