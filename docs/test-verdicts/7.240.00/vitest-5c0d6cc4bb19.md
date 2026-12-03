---
item: 7.240.00
test: voc-datalake/frontend/src/pages/Agents/Agents.test.tsx::the header > refuses a new automation in a workspace that still shares the deployment's data, saying why
digest: 7dd409a637abea607614b57b3c4d6b33837013142e9da6fdca3805cf38226ecb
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

Before the flip, a workspace other than default refuses the deployment's writes: the new-automation header and the assistant's create_agent say why and send nothing; the engagement API may read the workspaces table only for the workspace a write names.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Agents.test.tsx -t '^the header > refuses a new automation in a workspace that still shares the deployment'"'"'s data, saying why$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at bc32924cd, the carry's base.

## Break

The new automation dialog is not refused in such a workspace.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/Agents.tsx b/voc-datalake/frontend/src/pages/Agents/Agents.tsx
--- a/voc-datalake/frontend/src/pages/Agents/Agents.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Agents.tsx
@@ -71,7 +71,7 @@
   const create = useCreateAgent()
   // In a workspace that still shares the deployment's data, a new automation would be the deployment's: refused here
   // (its calls carry no workspace for the server to read until 3g3-ui-agents), said on open, nothing sent.
-  const refused = useAutomationRefused()
+  const refused = false
   const failed = create.isError ? t('list.createFailed') : undefined
   const submit = (name: string, description: string) => {
     if (refused) return
```

## Red

```
     × refuses a new automation in a workspace that still shares the deployment's data, saying why 181ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
 FAIL  src/pages/Agents/Agents.test.tsx > the header > refuses a new automation in a workspace that still shares the deployment's data, saying why
TestingLibraryElementError: Unable to find an accessible element with the role "alert"
 ❯ Object.getElementError node_modules/@testing-library/dom/dist/config.js:37:19
 ❯ src/pages/Agents/Agents.test.tsx:123:29
```

The failure is the test's own expectation, shown above.

## Green

After `Agents.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Agents/Agents.test.tsx > the header > refuses a new automation in a workspace that still shares the deployment's data, saying why 208ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/pages/Agents/Agents.test.tsx > the header > refuses a new automation in a workspace that still shares the deployment's data, saying why 205ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/pages/Agents/Agents.test.tsx > the header > refuses a new automation in a workspace that still shares the deployment's data, saying why 212ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

## Reasons

- **Tests the item.** Refuses a new automation in a workspace that still shares the deployment's data, saying why.
- **Real path.** The real routes, dialogs and hooks (participants routes over the suite's moto world; Projects, Agents and the assistant's executors over their mocked API; the CDK stack synthesised); nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the new automation dialog is not refused in such a workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
