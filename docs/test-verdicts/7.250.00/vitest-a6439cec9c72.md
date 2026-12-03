---
item: 7.250.00
test: voc-datalake/frontend/src/pages/Projects/Projects.test.tsx::Projects > create project > in a workspace that still shares the deployment's data (before the flip) > says the check could not be made, and keeps Create off, when the answer cannot be read
digest: ec40888223d7b8fd344a382d21946eafed131aa4b15c1ccbd4400a6a84a001c0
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

In a workspace that still shares the deployment's data, the new-project dialog says why as it opens and keeps Create off (while the answer comes, and saying so when it cannot be read); Public's hint names the deployment there, the workspace outside one; the engagement API refuses a new list, a list's members, a new person and a project's participants from a workspace other than default.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Projects/Projects.test.tsx -t '^Projects > create project > in a workspace that still shares the deployment'"'"'s data \(before the flip\) > says the check could not be made, and keeps Create off, when the answer cannot be read$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at bc32924cd, the carry's base.

## Break

A workspace check that cannot be read says nothing.

```diff
diff --git a/voc-datalake/frontend/src/pages/Projects/Projects.tsx b/voc-datalake/frontend/src/pages/Projects/Projects.tsx
--- a/voc-datalake/frontend/src/pages/Projects/Projects.tsx
+++ b/voc-datalake/frontend/src/pages/Projects/Projects.tsx
@@ -177,7 +177,7 @@
   // server's refusal; while the answer is coming, Create is simply off.
   const checkFailed = useWorkspaceCheckFailed()
   const serverRefusal = createMutation.isError ? sharedUntilSwitchedMessage(createMutation.error) : null
-  const notice = checkFailed ? t('createModal.workspaceCheckFailed') : serverRefusal
+  const notice = serverRefusal
   const createError = deploymentShared ? sharedUntilSwitchedText() : notice
   const handleCreate = () => {
     if (!refused && newProject.name.trim() !== '') {
```

## Red

```
         × says the check could not be made, and keeps Create off, when the answer cannot be read 5168ms
 Test Files  1 failed (1)
      Tests  1 failed | 39 skipped (40)
 FAIL  src/pages/Projects/Projects.test.tsx > Projects > create project > in a workspace that still shares the deployment's data (before the flip) > says the check could not be made, and keeps Create off, when the answer cannot be read
TestingLibraryElementError: Unable to find role="alert"
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ src/pages/Projects/Projects.test.tsx:356:37
```

The failure is the test's own expectation, shown above.

## Green

After `Projects.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Projects/Projects.test.tsx > Projects > create project > in a workspace that still shares the deployment's data (before the flip) > says the check could not be made, and keeps Create off, when the answer cannot be read 252ms
 Test Files  1 passed (1)
      Tests  1 passed | 39 skipped (40)
```

```
 ✓ src/pages/Projects/Projects.test.tsx > Projects > create project > in a workspace that still shares the deployment's data (before the flip) > says the check could not be made, and keeps Create off, when the answer cannot be read 271ms
 Test Files  1 passed (1)
      Tests  1 passed | 39 skipped (40)
```

```
 ✓ src/pages/Projects/Projects.test.tsx > Projects > create project > in a workspace that still shares the deployment's data (before the flip) > says the check could not be made, and keeps Create off, when the answer cannot be read 254ms
 Test Files  1 passed (1)
      Tests  1 passed | 39 skipped (40)
```

## Reasons

- **Tests the item.** Says the check could not be made, and keeps Create off, when the answer cannot be read.
- **Real path.** The real routes, dialogs and hooks (participants routes over the suite's moto world; Projects, Agents and the assistant's executors over their mocked API; the CDK stack synthesised); nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a workspace check that cannot be read says nothing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
