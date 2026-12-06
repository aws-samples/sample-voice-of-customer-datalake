---
item: 7.365.00
test: voc-datalake/frontend/e2e/tests/radar-workspace-brands.spec.ts::Radar brands in a workspace: a source names only its own list > in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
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

Train 5's carry follow-ups for 7.348.00 and 7.349.00: inside a workspace, the Radar brand list's Remove confirm now gives the 409's own fix (remove the Radar brand from each source that names it first, or keep the brand in the list), in 9 locales; the dev mock judges every key a workspace's own sources name, minus the kept ones, as the API does; and the e2e's cleanup deletes each scraper in its own scope.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/radar-workspace-brands.spec.ts -g '(^| )Radar brands in a workspace: a source names only its own list in acme, removing a brand a saved scraper names is refused with the server'"'"'s words; once no source names it, it goes$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` was made equal to train 8's frozen tip (the `tree` above),
through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), its Playwright command
narrowed by `-g` to this test (`removing a brand a saved scraper names is refused`), `--retries=0`, one worker, from the scratch tree's `e2e` folder. The author's
tree was not edited; the servers were stopped after each run.

## Break

The remove confirm's two sentences are swapped: the workspace's goes to the deployment, and the other way round.

```diff
diff --git a/voc-datalake/frontend/src/pages/Settings/RadarBrandsEditor.tsx b/voc-datalake/frontend/src/pages/Settings/RadarBrandsEditor.tsx
--- a/voc-datalake/frontend/src/pages/Settings/RadarBrandsEditor.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/RadarBrandsEditor.tsx
@@ -184,7 +184,7 @@
         onSave={() => onSave(draft)} />
       {removing === null ? null : (
         <ConfirmModal isOpen variant="danger" title={t('brands.removeTitle', { brand: removing.label })}
-          message={inWorkspace ? t('brands.removeMessageWorkspace') : t('brands.removeMessage')}
+          message={!inWorkspace ? t('brands.removeMessageWorkspace') : t('brands.removeMessage')}
           confirmLabel={t('brands.remove')}
           onConfirm={() => { setDraft(draft.filter((brand) => brand.key !== removing.key)); setRemoving(null) }}
           onCancel={() => setRemoving(null)} />
```

## Red

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:182:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
  1) [admin] › tests/radar-workspace-brands.spec.ts:182:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
    Error: expect(locator).toContainText(expected) failed
    Locator: getByRole('dialog', { name: 'Remove Rival Co. from Radar?', exact: true })
    Expected substring: "the save is refused and names them"
    Received string:    "Remove Rival Co. from Radar?Its stored reviews and releases are kept. The release scan stops searching for it, and the scrapers and connectors still set to this brand stop importing until you choose another brand for them. Save the brands to apply.CancelRemove"
    Timeout: 15000ms
      - Expect "toContainText" getByRole('dialog', { name: 'Remove Rival Co. from Radar?', exact: true }) with timeout 15000ms
      - waiting for getByRole('dialog', { name: 'Remove Rival Co. from Radar?', exact: true })
           - unexpected value "Remove Rival Co. from Radar?Its stored reviews and releases are kept. The release scan stops searching for it, and the scrapers and connectors still set to this brand stop importing until you choose another brand for them. Save the brands to apply.CancelRemove"
      199 |       const confirm = dialogNamed(page, `Remove ${RIVAL.label} from Radar?`)
      200 |       // The workspace's own words: the save is refused while a source names the brand.
```

The spec's own assertion failed, shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:182:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
  1 passed (7.3s)
```

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:182:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
  1 passed (7.3s)
```

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:182:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
  1 passed (7.4s)
```

## Reasons

- **tests_item**: the spec drives the item's own flow inside workspace acme, through its pickers and dialogs.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock, which keeps a brand list per
  workspace as the API does; the workspace entered through its picker.
- **fails_on_break**: with the break above, the spec fails at its own assertion.
- **not_tautology**: the brands, the workspace and the scraper are the spec's literals and the mock's seed.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock.
- **Judged** by voc-eval/237 on voc-lead's train 8 as 7.365.00 (at 6d33ae44c, tree 55c13f16), judged GO earlier at voc-mp-h's 58cb13e3b (working 7.354.00), whose change this carry holds line for line: the Break, Red and Green above are this run's.
