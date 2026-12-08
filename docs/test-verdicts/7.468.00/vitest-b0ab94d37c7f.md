---
item: 7.468.00
test: voc-datalake/frontend/src/pages/Agents/Automations/AutomationsNoOwner.test.tsx::an automation on with no owner, on the list > is owned by Enable, its notice saying it now runs as you
digest: 28381752efb6a035b0590a4a84c878fc79a2090ee9038b85150cbe6c57eca2c0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: e1b8b3850
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Agents page says when an automation that is on has no owner to run as, and offers Enable, which makes you its owner.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Automations/AutomationsNoOwner.test.tsx -t '^an automation on with no owner, on the list > is owned by Enable, its notice saying it now runs as you$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to train 29's frozen tip (the `tree` above), with its staged landing fix (tree 43c81783) overlaid, recorded at e1b8b3850.

## Break

Enabling an automation with no owner says it is enabled, not that it now runs as the one enabling it.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/Automations/useAutomationActions.tsx b/voc-datalake/frontend/src/pages/Agents/Automations/useAutomationActions.tsx
--- a/voc-datalake/frontend/src/pages/Agents/Automations/useAutomationActions.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Automations/useAutomationActions.tsx
@@ -79,7 +79,7 @@
   const engineering = isEngineeringAgent(agent)
   const openSetup = (focus: DrawerFocus) => { feedback.clear(); setDialog({ kind: 'setup', focus }) }
   // (7.468.00: an automation with no owner takes the one enabling it, as an engineering one always does)
-  const runsAsYou = engineering || !agent.owner_sub
+  const runsAsYou = engineering  // voc-eval break
   const enable = () => setEnabled.mutate(true, {
     onSuccess: () => feedback.say(runsAsYou ? t('automations.notice.enabledRunsAsYou', { name }) : t('automations.notice.enabled', { name })),
     onError: (error) => {
```

## Red

```
     × is owned by Enable, its notice saying it now runs as you 5144ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/pages/Agents/Automations/AutomationsNoOwner.test.tsx > an automation on with no owner, on the list > is owned by Enable, its notice saying it now runs as you
TestingLibraryElementError: Unable to find an element with the text: Weekly digest enabled. Runs as you.. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ src/pages/Agents/Automations/AutomationsNoOwner.test.tsx:63:22
```

The failure is the test's own expectation, shown above.

## Green

After `useAutomationActions.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Agents/Automations/AutomationsNoOwner.test.tsx > an automation on with no owner, on the list > is owned by Enable, its notice saying it now runs as you 161ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/Agents/Automations/AutomationsNoOwner.test.tsx > an automation on with no owner, on the list > is owned by Enable, its notice saying it now runs as you 147ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/Agents/Automations/AutomationsNoOwner.test.tsx > an automation on with no owner, on the list > is owned by Enable, its notice saying it now runs as you 140ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Is owned by Enable, its notice saying it now runs as you.
- **Real path.** The Agents page's own state rules and list (automationState.ts, AutomationCells.tsx, useAutomationActions.tsx), rendered as the app renders them with the API's answers faked at fetch; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (enabling an automation with no owner says it is enabled, not that it now runs as the one enabling it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
