---
item: 7.625.00
test: voc-datalake/frontend/src/pages/Agents/ModelsSection.modelCheck.test.tsx::an agent's role models under the model check > keeps a saved model the check fails as its option, said so, and offers the passing ones
digest: a0f2075b57bad09ea0a3ea76bb1d93631962228cccf1641d3f0dbfb2d76ed1e5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/ModelsSection.modelCheck.test.tsx -t '^an agent'"'"'s role models under the model check > keeps a saved model the check fails as its option, said so, and offers the passing ones$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first and second parts applied, unstaged: S3, S4's hand-over 1 and voc-mp-d's -7621-2, -7625-4 and gaps parts A and B) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

The role select lists the failing models other than the saved one, so a saved model the check fails is no longer its option. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/AgentSections.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/AgentSections.tsx
@@ -197,1 +197,1 @@
-              {unavailable.filter((m) => m.id === draft.models[role]).map((m) => (
+              {unavailable.filter((m) => m.id !== draft.models[role]).map((m) => (
```

## Red

```
 ❯ src/pages/Agents/ModelsSection.modelCheck.test.tsx (1 test | 1 failed) 111ms
   ❯ an agent's role models under the model check (1)
     × keeps a saved model the check fails as its option, said so, and offers the passing ones 110ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Agents/ModelsSection.modelCheck.test.tsx > an agent's role models under the model check > keeps a saved model the check fails as its option, said so, and offers the passing ones
AssertionError: expected [ [ 'Settings default', …(1) ], '' ] to strictly equal [ [ 'Settings default', …(2) ], …(1) ]
- Expected
+ Received
-     "Claude Opus 5.5 (does not pass the model check now)",
-   "global.anthropic.claude-opus-5-5",
+   "",
 ❯ src/pages/Agents/ModelsSection.modelCheck.test.tsx:36:65
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Agents/ModelsSection.modelCheck.test.tsx > an agent's role models under the model check > keeps a saved model the check fails as its option, said so, and offers the passing ones 106ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

```
 ✓ src/pages/Agents/ModelsSection.modelCheck.test.tsx > an agent's role models under the model check > keeps a saved model the check fails as its option, said so, and offers the passing ones 101ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

```
 ✓ src/pages/Agents/ModelsSection.modelCheck.test.tsx > an agent's role models under the model check > keeps a saved model the check fails as its option, said so, and offers the passing ones 100ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S4: the AI models page and the pickers say the model check)'s rules, the one the break above breaks (the role select lists the failing models other than the saved one, so a saved model the check fails is no longer its option).
- **real_path**: it drives the product's own code (AgentSections.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
