---
item: 7.245.00
test: voc-datalake/frontend/e2e/tests/connector-app-names.spec.ts::an app connector name its reviews could not be imported under > mock: "Example #1" is refused above Add App and nothing is saved; a plain name saves
digest: 0bec6e574e8fa298e17e8081d92075855f585e923a2d66b9f586ae5778221906
verdict: ACCEPT
evaluator: voc-eval/156
author: voc-mp-e/author
sha: 5e5041841
tree: d331d4c1328bf4c152b08832b7b488f006ae2a72
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An app-review connector saved under a name its reviews could never be imported under is refused: on /scrapers, New
source → iPhone app (App Store) → Add App, the name "Example #1" gets the save's 400, the form says why above its
button in the server's words and stays open, and nothing is saved; the same app under a plain name saves, and the save
answers the source its reviews are stored under (`<name>_iOS`).

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/connector-app-names.spec.ts -g '(^| )an app connector name its reviews could not be imported under mock: "Example #1" is refused above Add App and nothing is saved; a plain name saves$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above),
through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), its Playwright command
narrowed by `-g` to this test (`is refused above Add App`), `--project=admin`, `--retries=0`, one worker, from the
scratch tree's `e2e` folder. The author's tree was not edited; the servers were stopped after each run.

## Break

The connector form says the generic save failure above Add App, not the server's reason (`appSaveMessage`).

```diff
diff --git a/voc-datalake/frontend/src/pages/Scrapers/appSave.ts b/voc-datalake/frontend/src/pages/Scrapers/appSave.ts
--- a/voc-datalake/frontend/src/pages/Scrapers/appSave.ts
+++ b/voc-datalake/frontend/src/pages/Scrapers/appSave.ts
@@ -50,5 +50,5 @@
     const twin = storedTwin(apps, sent, pluginId)
     if (twin !== undefined) return t(appCopy(pluginId).alreadySource, { name: appField(twin, 'app_name') })
   }
-  return serverReason(error) ?? t('pluginConfig.saveFailed')
+  return t('pluginConfig.saveFailed')
 }
```

## Red

```
[1/1] [admin] › tests/connector-app-names.spec.ts:73:3 › an app connector name its reviews could not be imported under › mock: "Example #1" is refused above Add App and nothing is saved; a plain name saves
  1) [admin] › tests/connector-app-names.spec.ts:73:3 › an app connector name its reviews could not be imported under › mock: "Example #1" is refused above Add App and nothing is saved; a plain name saves
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(locator).toHaveText(expected) failed",
    + ]
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
  1 failed
    [admin] › tests/connector-app-names.spec.ts:73:3 › an app connector name its reviews could not be imported under › mock: "Example #1" is refused above Add App and nothing is saved; a plain name saves
```

The spec's own step failed at its assertion on the form's alert (`toHaveText` of the server's sentence): the form said
the generic failure. (On origin's `mock-server.js`, which saves the name, the same spec fails at its status assertion,
`the save of "Example #1"`; that file is the mock's, so it is not this record's break.)

## Green

Three runs on the staged tree (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/connector-app-names.spec.ts:73:3 › an app connector name its reviews could not be imported under › mock: "Example #1" is refused above Add App and nothing is saved; a plain name saves
  1 passed (5.5s)
```

```
[1/1] [admin] › tests/connector-app-names.spec.ts:73:3 › an app connector name its reviews could not be imported under › mock: "Example #1" is refused above Add App and nothing is saved; a plain name saves
  1 passed (5.4s)
```

```
[1/1] [admin] › tests/connector-app-names.spec.ts:73:3 › an app connector name its reviews could not be imported under › mock: "Example #1" is refused above Add App and nothing is saved; a plain name saves
  1 passed (5.3s)
```

## Reasons

- **tests_item**: the connector form refuses "Example #1" with the server's sentence above Add App, keeps what was
  typed, saves nothing, and then saves the plain name with its `source_platform`.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock, whose app save copies the API's
  rule (`mock-app-names.js`, pinned to it by `scripts/mock-app-names.test.mjs`); entered from the Scrapers page as a
  person does.
- **fails_on_break**: with the form's reason dropped, the spec fails at its own alert assertion.
- **not_tautology**: the refused name, the sentence and the expected `Example One_iOS` are the spec's literals.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list (MOCK_SPEC_NAMES), named by `-g`, run alone on its own fresh mock;
  it cleans what it saved before and after.
