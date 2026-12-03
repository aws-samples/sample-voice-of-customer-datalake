---
item: 7.250.00
test: voc-datalake/frontend/e2e/tests/promote-refused.spec.ts::Promote in a workspace that shares the deployment's data > Promote from a workspace other than default is refused, saying why, and the request is not planned
digest: 427c6e70b9faba886a57f86a52a107771891ab7cfba48d0ae5a6b321b2848de4
verdict: ACCEPT
evaluator: voc-eval/161
author: voc-mp-c/author
sha: bc32924cd
tree: 226e963e0158d6e9a0e44c4aad44ec4f19647f0c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Before the flip, a feature request's Promote from a workspace other than default is refused: the Promote panel says why
(the deployment's data is shared until workspaces are switched on) and the request is not planned (still under
review, linked to no project).

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/promote-refused.spec.ts -g '(^| )Promote in a workspace that shares the deployment'"'"'s data Promote from a workspace other than default is refused, saying why, and the request is not planned$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above),
through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), its Playwright command
narrowed by `-g` to this test (`Promote from a workspace other than default`), `--retries=0`, one worker, from the
scratch tree's `e2e` folder. The spec switches the mock's workspaces on before and off after. The author's tree was not
edited; the servers were stopped after each run.

## Break

The Promote panel never shows its write's error.

```diff
diff --git a/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx b/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
--- a/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
+++ b/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
@@ -84,7 +84,7 @@
           {(id) => <input id={id} className="input w-full" value={newName} maxLength={200} onChange={(e) => setNewName(e.target.value)} />}
         </LabeledField>
       ) : null}
-      <WriteError error={promote.error} />
+      <WriteError error={null} />
       {result ? <PromoteOutcome result={result} /> : null}
       <button type="button" className="btn btn-primary btn-sm" disabled={!ready || promote.isPending}
         onClick={() => promote.mutate({ choice, newName })}>
```

## Red

```
[1/1] [admin] › tests/promote-refused.spec.ts:36:3 › Promote in a workspace that shares the deployment's data › Promote from a workspace other than default is refused, saying why, and the request is not planned
  1) [admin] › tests/promote-refused.spec.ts:36:3 › Promote in a workspace that shares the deployment's data › Promote from a workspace other than default is refused, saying why, and the request is not planned
    Error: expect(locator).toHaveText(expected) failed
    Locator: getByRole('dialog', { name: 'Single sign-on with SAML for customer admins' }).getByRole('region', { name: 'Promote to project' }).getByRole('alert')
    Expected pattern: /^Projects, people and agents are shared across the deployment until workspaces are switched on/
    Timeout: 15000ms
    Error: element(s) not found
      - Expect "toHaveText" getByRole('dialog', { name: 'Single sign-on with SAML for customer admins' }).getByRole('region', { name: 'Promote to project' }).getByRole('alert') with timeout 15000ms
      - waiting for getByRole('dialog', { name: 'Single sign-on with SAML for customer admins' }).getByRole('region', { name: 'Promote to project' }).getByRole('alert')
      47 |     await expect(project).not.toHaveValue('__new__')
      48 |     await promote.getByRole('button', { name: 'Promote' }).click()
    > 49 |     await expect(promote.getByRole('alert')).toHaveText(REFUSAL)
```

The spec's own `toHaveText` on the panel's alert failed: no alert was shown.

## Green

Three runs on the staged tree (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/promote-refused.spec.ts:36:3 › Promote in a workspace that shares the deployment's data › Promote from a workspace other than default is refused, saying why, and the request is not planned
  1 passed (3.7s)
```

```
[1/1] [admin] › tests/promote-refused.spec.ts:36:3 › Promote in a workspace that shares the deployment's data › Promote from a workspace other than default is refused, saying why, and the request is not planned
  1 passed (3.7s)
```

```
[1/1] [admin] › tests/promote-refused.spec.ts:36:3 › Promote in a workspace that shares the deployment's data › Promote from a workspace other than default is refused, saying why, and the request is not planned
  1 passed (4.5s)
```

## Reasons

- **tests_item**: Promote from a workspace other than default is refused, the panel says why, and the request stays
  as it was (status and project read back).
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock, which refuses the deployment's
  write as the server does (mock-workspaces.js refuseDeploymentWrite); the workspace entered through its picker.
- **fails_on_break**: with the panel's error hidden, the spec fails at its own alert assertion.
- **not_tautology**: the refusal's words, the project and the request are the spec's literals and the mock's seed.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock.
