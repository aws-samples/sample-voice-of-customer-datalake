---
item: 7.448.00
test: voc-datalake/frontend/e2e/tests/participant-settings-refused.spec.ts::The participants' email settings in a workspace that shares the deployment's data > a save from a workspace other than default is refused, saying why, and the settings stay
digest: 56019b5e5c3640471ac6bd286fc5422ef8d0d78cf5e14a37ccdb5a8ad149e8a0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: a38210c7d
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

`PUT /participants/settings` saves the deployment's row and now refuses from a workspace other than default, as the lists' and people's writes do, until the switch routes it; the dev mock refuses it the same way.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/participant-settings-refused.spec.ts -g '(^| )The participants'"'"' email settings in a workspace that shares the deployment'"'"'s data a save from a workspace other than default is refused, saying why, and the settings stay$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend` and `scripts` were made equal to train 27's frozen
tip (the `tree` above), through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run),
this test in its first pass, the second (`@switched`) pass a no-op, narrowed by `-g` to it, `--retries=0`, one
worker, from the scratch tree's `e2e` folder. The author's tree was not edited; the servers were stopped after each
run.

## Break

The app no longer says why a participants request was refused from a workspace that shares the deployment's data:
the card's alert falls back to the status's sentence, not the workspaces' one.

```diff
diff --git a/voc-datalake/frontend/src/pages/Participants/participantErrors.ts b/voc-datalake/frontend/src/pages/Participants/participantErrors.ts
--- a/voc-datalake/frontend/src/pages/Participants/participantErrors.ts
+++ b/voc-datalake/frontend/src/pages/Participants/participantErrors.ts
@@ -43,6 +43,6 @@
 }
 
 export function participantErrorMessage(error: unknown, t: Translate): string {
-  return sharedUntilSwitchedMessage(error) ?? reasonSentence(reasonCodes(error), t)
+  return reasonSentence(reasonCodes(error), t)  // voc-eval break
     ?? statusSentence(apiErrorStatus(error), t)
 }
```

## Red

```
[1/1] [admin] › tests/participant-settings-refused.spec.ts:38:3 › The participants' email settings in a workspace that shares the deployment's data › a save from a workspace other than default is refused, saying why, and the settings stay
  1) [admin] › tests/participant-settings-refused.spec.ts:38:3 › The participants' email settings in a workspace that shares the deployment's data › a save from a workspace other than default is refused, saying why, and the settings stay
    Error: expect(locator).toHaveText(expected) failed
    Locator: getByRole('region', { name: 'Participant email' }).getByRole('alert')
    Expected pattern: /^Projects, people and agents are shared across the deployment until workspaces are switched on/
    Received string:  "Something went wrong. Please try again."
    Timeout: 15000ms
      50 |     await card.getByRole('button', { name: 'Save' }).click()
      51 |
    > 52 |     await expect(card.getByRole('alert')).toHaveText(REFUSAL)
      53 |     // The deployment's settings did not change.
      54 |     const after = await apiCall('admin', 'GET', '/participants/settings')
      55 |     expect([after.status, senderName(after.body)]).toStrictEqual([200, before])
  1 failed
```

The spec's own assertion (line 52, the refusal shown in the card's alert) failed.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/participant-settings-refused.spec.ts:38:3 › The participants' email settings in a workspace that shares the deployment's data › a save from a workspace other than default is refused, saying why, and the settings stay
  1 passed (4.9s)
```

```
[1/1] [admin] › tests/participant-settings-refused.spec.ts:38:3 › The participants' email settings in a workspace that shares the deployment's data › a save from a workspace other than default is refused, saying why, and the settings stay
  1 passed (3.5s)
```

```
[1/1] [admin] › tests/participant-settings-refused.spec.ts:38:3 › The participants' email settings in a workspace that shares the deployment's data › a save from a workspace other than default is refused, saying why, and the settings stay
  1 passed (3.5s)
```

## Reasons

- **tests_item**: the spec goes into Acme Outfitters through the picker, types a sender name on the boards' access
  page and saves: the save is refused with the workspaces' sentence (common.json workspaces.sharedUntilSwitched), and
  the deployment's settings, read back from the mock, are as they were.
- **real_path**: the real app (Vite over the scratch frontend) driven through the page: the picker, the boards' access
  page, its Participant email card and its error alert are the app's own; the refusal comes from the dev mock, which
  refuses as the server does (mock-workspaces.js refuseDeploymentWrite); the server's own refusal is pinned by the
  item's pytest tests.
- **fails_on_break**: with the break above, the spec fails at its own assertion (the refusal shown, but not why).
- **not_tautology**: the typed sender name is never the mock's seeded one, and the settings are read back from the
  mock before and after, so a save that went through would show.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list (e2e/lib/mock-specs.ts), named by `-g`, run alone on its own fresh
  mock; its skip (not the mock) did not fire.
- **Judged** by voc-eval/248 on voc-lead's train 27 as 7.448.00 (at a38210c7d, tree 65a450f7), taken from voc-eval3's queue
  with its agreement: the Break, Red and Green above are this run's.
