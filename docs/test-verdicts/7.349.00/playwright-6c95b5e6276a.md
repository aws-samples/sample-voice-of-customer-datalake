---
item: 7.349.00
test: voc-datalake/frontend/e2e/tests/radar-workspace-brands.spec.ts::Radar brands in a workspace: a source names only its own list > in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
digest: 4e6b8af536cacf087384dadf6c937a86a9c980f5c48b38f9343942e337483b9a
verdict: ACCEPT
evaluator: voc-eval/235
author: voc-mp-h
sha: 4040f1ff3
tree: 193798f9e6ea8aad4b644ba75d13052c48cdb041
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Inside a workspace, the Radar brand list's Remove confirm says the save is refused while a scraper, an app connector or a review page still names the brand (`radar:brands.removeMessageWorkspace`, 9 locales, chosen by `useCurrentWorkspace()`); deployment-wide the confirm is unchanged.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/radar-workspace-brands.spec.ts -g '(^| )Radar brands in a workspace: a source names only its own list in acme, removing a brand a saved scraper names is refused with the server'"'"'s words; once no source names it, it goes$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` was made equal to train 6's tip (the `tree` above), through
the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), its Playwright command narrowed by
`-g` to this test (`removing a brand a saved scraper names is refused`), `--retries=0`, one worker, from the scratch
tree's `e2e` folder. The author's tree was not edited; the servers were stopped after each run.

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
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:176:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
  1) [admin] › tests/radar-workspace-brands.spec.ts:176:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
    Error: expect(locator).toContainText(expected) failed
    Locator: getByRole('dialog', { name: 'Remove Rival Co. from Radar?', exact: true })
    Expected substring: "the save is refused and names them"
    Received string:    "Remove Rival Co. from Radar?Its stored reviews and releases are kept. The release scan stops searching for it, and the scrapers and connectors still set to this brand stop importing until you choose another brand for them. Save the brands to apply.CancelRemove"
    Timeout: 15000ms
      - Expect "toContainText" getByRole('dialog', { name: 'Remove Rival Co. from Radar?', exact: true }) with timeout 15000ms
      - waiting for getByRole('dialog', { name: 'Remove Rival Co. from Radar?', exact: true })
           - unexpected value "Remove Rival Co. from Radar?Its stored reviews and releases are kept. The release scan stops searching for it, and the scrapers and connectors still set to this brand stop importing until you choose another brand for them. Save the brands to apply.CancelRemove"
      193 |       const confirm = dialogNamed(page, `Remove ${RIVAL.label} from Radar?`)
      194 |       // The workspace's own words: the save is refused while a source names the brand.
```

The spec's own `toContainText` on acme's "Remove Rival Co. from Radar?" confirm failed: it showed the deployment's
sentence, not the workspace's.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:176:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
  1 passed (7.0s)
```

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:176:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
  1 passed (6.8s)
```

```
[1/1] [admin] › tests/radar-workspace-brands.spec.ts:176:3 › Radar brands in a workspace: a source names only its own list › in acme, removing a brand a saved scraper names is refused with the server's words; once no source names it, it goes
  1 passed (7.5s)
```

## Reasons

- **tests_item**: inside acme, the Remove confirm says the save is refused while a source names the brand.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock; the workspace entered through its
  picker, its brand editor opened and its Remove clicked.
- **fails_on_break**: with the confirm's two sentences swapped, the spec fails at its own `toContainText` on the dialog.
- **not_tautology**: the dialog's title and sentence are the spec's literals and the locale's text.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock.
- **Re-recorded** by voc-eval/235 at 4040f1ff3 (tree 193798f9): the records review found the earlier record's break was
  7.348.00's (the list save's 409); this one is 7.349.00's own (the confirm's wording).
