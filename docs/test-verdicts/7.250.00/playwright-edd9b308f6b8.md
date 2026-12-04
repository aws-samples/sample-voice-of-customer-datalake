---
item: 7.250.00
test: voc-datalake/frontend/e2e/tests/promote-refused.spec.ts::Promote in a workspace that shares the deployment's data > Promote from a workspace other than default is refused, saying why, and the request is not planned
digest: 7414197fe5a13342c1c2ddddb7c495d78528147ba63dfbd21c622723603f1e7e
verdict: ACCEPT
evaluator: voc-eval/221
author: voc-mp-c/author
sha: 2c21dbb4c
tree: 70fee7cb4fa23d12dc33750fe590d17aa5af61b4
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A feature request's Promote from a workspace that still shares the deployment's people is refused up front: the Promote
panel says why in a note, keeps Promote off (with the projects' switch on as well: 3h-S12a-1, the server would refuse
the Promote, and a new project would be made for it), and the request is not planned (still under review, linked to no
project).

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/promote-refused.spec.ts -g '(^| )Promote in a workspace that shares the deployment'"'"'s data Promote from a workspace other than default is refused, saying why, and the request is not planned$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above),
through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), its Playwright command
narrowed by `-g` to this test (`Promote from a workspace other than default is refused`), `--retries=0`, one worker,
from the scratch tree's `e2e` folder. The spec switches the mock's workspaces on before and off after. The author's tree
was not edited; the servers were stopped after each run.

## Break

Promote stays on in a workspace that still shares the deployment's people (the panel's refusal dropped from `ready`).

```diff
diff --git a/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx b/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
--- a/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
+++ b/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
@@ -70,7 +70,7 @@
   // (said only once the server answered that it shares: while the answer is coming, Promote is simply off)
   const shared = useDeploymentShared()
   const sharedText = useSharedRefusalText()
-  const ready = !refused && choice !== '' && (choice !== NEW_PROJECT || newName.trim() !== '')
+  const ready = choice !== '' && (choice !== NEW_PROJECT || newName.trim() !== '')
   return (
     <section className="card p-3 space-y-3" aria-label={t('promote.title')}>
       <h3 className="text-sm font-medium text-text">{t('promote.title')}</h3>
```

## Red

```
[1/1] [admin] › tests/promote-refused.spec.ts:36:3 › Promote in a workspace that shares the deployment's data › Promote from a workspace other than default is refused, saying why, and the request is not planned
  1) [admin] › tests/promote-refused.spec.ts:36:3 › Promote in a workspace that shares the deployment's data › Promote from a workspace other than default is refused, saying why, and the request is not planned
    Error: expect(locator).toBeDisabled() failed
    Locator:  getByRole('dialog', { name: 'Single sign-on with SAML for customer admins' }).getByRole('region', { name: 'Promote to project' }).getByRole('button', { name: 'Promote' })
    Expected: disabled
    Received: enabled
    Timeout:  15000ms
      - Expect "toBeDisabled" getByRole('dialog', { name: 'Single sign-on with SAML for customer admins' }).getByRole('region', { name: 'Promote to project' }).getByRole('button', { name: 'Promote' }) with timeout 15000ms
      - waiting for getByRole('dialog', { name: 'Single sign-on with SAML for customer admins' }).getByRole('region', { name: 'Promote to project' }).getByRole('button', { name: 'Promote' })
           - unexpected value "enabled"
      48 |     // (3h-S12a-1: refused up front, as a new project's dialog is: the panel says why and keeps Promote off)
      49 |     await expect(promote.getByRole('note')).toHaveText(REFUSAL)
```

The spec's own `toBeDisabled` on the Promote button failed: the button was on.

## Green

Three runs on the staged tree (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/promote-refused.spec.ts:36:3 › Promote in a workspace that shares the deployment's data › Promote from a workspace other than default is refused, saying why, and the request is not planned
  1 passed (4.5s)
```

```
[1/1] [admin] › tests/promote-refused.spec.ts:36:3 › Promote in a workspace that shares the deployment's data › Promote from a workspace other than default is refused, saying why, and the request is not planned
  1 passed (3.7s)
```

```
[1/1] [admin] › tests/promote-refused.spec.ts:36:3 › Promote in a workspace that shares the deployment's data › Promote from a workspace other than default is refused, saying why, and the request is not planned
  1 passed (3.7s)
```

## Reasons

- **tests_item**: Promote from a workspace other than default is refused up front: the panel's note says why, Promote
  is off, and the request stays as it was (status and project read back).
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock, which answers the current
  workspace as sharing; the workspace entered through its picker.
- **fails_on_break**: with the panel's refusal dropped, the spec fails at its own `toBeDisabled` assertion.
- **not_tautology**: the refusal's words, the project and the request are the spec's literals and the mock's seed.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock.
- **Recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 (tree 70fee7cb, at 2c21dbb4c), re-recorded: the spec changed with 7.294.00 (the panel now says why up front, in a note, and keeps Promote off, so its break is that rule's: before, the Promote's refused write showed an alert).
