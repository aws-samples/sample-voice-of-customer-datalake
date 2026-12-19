---
item: 7.614.00
test: voc-datalake/lib/stacks/engineering-runtime.test.ts::with -c engineeringAgents=true > the learning loop (a run's retrospective, lambda/engineering/learning/) > grants the agents' own model (Fable 5.2) by default, priced by the runtime's defaults (7.614.00)
digest: 25f738a603a7347d39578eeccac2096b4419997fee18ed06cf792fbbbe8148f6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-runtime.test.ts -t '^with -c engineeringAgents=true > the learning loop \(a run'"'"'s retrospective, lambda\/engineering\/learning\/\) > grants the agents'"'"' own model \(Fable 5\.2\) by default, priced by the runtime'"'"'s defaults \(7\.614\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (12f9613e8 with voc-mp-e's 2713e4530 applied, unstaged) at 12f9613e8d27930df7165dd2accf0b2865e263e1 (tree 8fe7cd1c), the gate's own pinned command. The author's tree was not edited.

## Break

The agents' own model is granted only where -c engineeringModelPrices prices it, as before 7.614.00 (the runtime's default price no longer counts). In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/engineering-runtime-grants.ts
+++ b/voc-datalake/lib/stacks/engineering-runtime-grants.ts
@@ -442,1 +442,1 @@
-  return AGENT_ONLY_MODEL_IDS.filter((id) => DEFAULT_PRICED_AGENT_MODEL_IDS.includes(id) || id in priced);
+  return AGENT_ONLY_MODEL_IDS.filter((id) => id in priced);  // voc-eval2 break
```

## Red

```
 ❯ lib/stacks/engineering-runtime.test.ts (90 tests | 1 failed | 89 skipped) 5211ms
   ❯ with -c engineeringAgents=true (85)
     ❯ the learning loop (a run's retrospective, lambda/engineering/learning/) (25)
       × grants the agents' own model (Fable 5.2) by default, priced by the runtime's defaults (7.614.00) 61ms
 Test Files  1 failed (1)
      Tests  1 failed | 89 skipped (90)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/engineering-runtime.test.ts > with -c engineeringAgents=true > the learning loop (a run's retrospective, lambda/engineering/learning/) > grants the agents' own model (Fable 5.2) by default, priced by the runtime's defaults (7.614.00)
AssertionError: the given combination of arguments (undefined and string) is invalid for this assertion. You can use an array, a map, an object, a set, a string, or a weakset instead of a string
 ❯ lib/stacks/engineering-runtime.test.ts:743:38
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/engineering-runtime.test.ts > with -c engineeringAgents=true > the learning loop (a run's retrospective, lambda/engineering/learning/) > grants the agents' own model (Fable 5.2) by default, priced by the runtime's defaults (7.614.00) 15ms
 Test Files  1 passed (1)
      Tests  1 passed | 89 skipped (90)
```

```
 ✓ lib/stacks/engineering-runtime.test.ts > with -c engineeringAgents=true > the learning loop (a run's retrospective, lambda/engineering/learning/) > grants the agents' own model (Fable 5.2) by default, priced by the runtime's defaults (7.614.00) 81ms
 Test Files  1 passed (1)
      Tests  1 passed | 89 skipped (90)
```

```
 ✓ lib/stacks/engineering-runtime.test.ts > with -c engineeringAgents=true > the learning loop (a run's retrospective, lambda/engineering/learning/) > grants the agents' own model (Fable 5.2) by default, priced by the runtime's defaults (7.614.00) 17ms
 Test Files  1 passed (1)
      Tests  1 passed | 89 skipped (90)
```

## Reasons

- **tests_item**: the test pins one of 7.614.00 (Fable 5.2 on the native harness, priced by default, held by the account's data retention)'s rules, the one the break above breaks (the agents' own model is granted only where -c engineeringModelPrices prices it, as before 7.614.00 (the runtime's default price no longer counts)).
- **real_path**: it drives the product's own code (engineering-runtime-grants.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its `toContain('inference-profile/global.anthropic.claude-fable-5-2')` fails (line 739): no Fable policy is made, so the policy it reads is undefined and the matcher refuses it.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
