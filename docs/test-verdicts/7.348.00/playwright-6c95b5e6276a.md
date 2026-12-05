---
item: 7.348.00
test: voc-datalake/frontend/e2e/tests/radar-workspace-brands.spec.ts::Radar brands in a workspace: a source names only its own list > in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
digest: 4e6b8af536cacf087384dadf6c937a86a9c980f5c48b38f9343942e337483b9a
verdict: ACCEPT
evaluator: voc-eval/234
author: voc-mp-h
sha: 9b4c9ecb6
tree: f9d22273ef3c621d54efbd64a914fbdc777089b8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Radar's brand claims in a workspace, R3b, the last slice, after 7.339.00 (R3a): what 7.339.00's records review and its own reviews left, and the source profiles' and the walk's tidy-up. Inside workspace acme, the Radar brand editor's Remove of a brand a saved scraper names is
refused on Save with the server's words (and, for 7.349.00, the confirm says so first); once no source names it, the
brand goes.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/radar-workspace-brands.spec.ts -g '(^| )Radar brands in a workspace: a source names only its own list in acme, removing a brand a saved scraper names is refused with the server'"'"'s words; once no source names it, it goes$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` was made equal to train 5's tip (the `tree` above), through
the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), its Playwright command narrowed by
`-g` to this test (`removing a brand a saved scraper names is refused`), `--retries=0`, one worker, from the scratch
tree's `e2e` folder. The author's tree was not edited; the servers were stopped after each run.

## Break

The web app saves the brand list in the deployment's scope even inside a workspace (`radarApi.saveBrands`'s PUT with no
`X-Workspace-Id`), so the workspace's refusal never answers: the deployment's list is saved instead.

```diff
diff --git a/voc-datalake/frontend/src/api/radarApi.ts b/voc-datalake/frontend/src/api/radarApi.ts
--- a/voc-datalake/frontend/src/api/radarApi.ts
+++ b/voc-datalake/frontend/src/api/radarApi.ts
@@ -74,7 +74,7 @@
 
   /** Replace the whole brand list (admin). Removing a brand keeps its stored reviews and releases. */
   saveBrands: async (brands: readonly RadarBrandInput[]): Promise<RadarBrandEntry[]> =>
-    normalizeRadarBrands(await fetchApi<unknown>('/radar/brands', put({ brands }))),
+    normalizeRadarBrands(await fetchApi<unknown>('/radar/brands', put({ brands }), 'deployment')),
 
   /** One Radar review with its enrichment, or null when the answer carries none (404 throws). */
   getReview: async (brand: string, feedbackId: string): Promise<RadarReviewDetail | null> =>
```

## Red

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:176:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
  1) [admin] › tests/radar-workspace-brands.spec.ts:176:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
    Error: expect(received).toBe(expected) // Object.is equality
    Expected: "ws_01JCACME0000000000000000A1"
    Received: undefined
      198 |       const response = page.waitForResponse((res) => isApi(res, 'PUT', brandsPut))
      199 |       await page.getByRole('button', { name: TEXT.saveBrands, exact: true }).click()
    > 200 |       expect((await request).headers()['x-workspace-id']).toBe(workspace)
      201 |       return { tracked, status: (await response).status() }
      202 |     }
      203 |
  1 failed
```

The spec's own `toBe` on the save's answer failed: the deployment's 200, not the workspace's 409.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:176:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
  1 passed (7.8s)
```

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:176:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
  1 passed (8.3s)
```

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:176:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
  1 passed (7.0s)
```

## Reasons

- **tests_item**: in acme the brand editor's Remove of a brand a saved scraper names is refused with the server's words,
  and goes once no source names it.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock, which refuses the drop as the API
  does (api/radar_handler.py); the workspace entered through its picker.
- **fails_on_break**: with the brand list saved in the deployment's scope inside a workspace, the spec fails at its own
  `toBe` on the save's status.
- **not_tautology**: the brand, the scraper and the refusal's words are the spec's literals and the mock's seed.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock.
- **Recorded** by voc-eval/234 on voc-lead's train 5 (tree f9d22273, at 9b4c9ecb6), the first record of this test under 7.348.00.
