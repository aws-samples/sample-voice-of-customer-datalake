---
item: 7.614.00
test: voc-datalake/lib/stacks/engineering-runtime.test.ts::with -c engineeringAgents=true > the learning loop (a run's retrospective, lambda/engineering/learning/) > grants the agents' own model (Fable 5.2) by default, priced by the runtime's defaults (7.614.00)
digest: edebde80f270763c9762f9161c47fc931400d176af2fc807b14e5f3896ba1547
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 12f9613e8d27930df7165dd2accf0b2865e263e1
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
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
@@ -412,1 +412,1 @@
-  return AGENT_ONLY_MODEL_IDS.filter((id) => DEFAULT_PRICED_AGENT_MODEL_IDS.includes(id) || id in priced);
+  return AGENT_ONLY_MODEL_IDS.filter((id) => id in priced);  // voc-eval2 break
```

## Red

```
 ❯ lib/stacks/engineering-runtime.test.ts (90 tests | 1 failed | 89 skipped) 1920ms
   ❯ with -c engineeringAgents=true (85)
     ❯ the learning loop (a run's retrospective, lambda/engineering/learning/) (25)
       × grants the agents' own model (Fable 5.2) by default, priced by the runtime's defaults (7.614.00) 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 89 skipped (90)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/engineering-runtime.test.ts > with -c engineeringAgents=true > the learning loop (a run's retrospective, lambda/engineering/learning/) > grants the agents' own model (Fable 5.2) by default, priced by the runtime's defaults (7.614.00)
AssertionError: the given combination of arguments (undefined and string) is invalid for this assertion. You can use an array, a map, an object, a set, a string, or a weakset instead of a string
 ❯ lib/stacks/engineering-runtime.test.ts:739:38
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/engineering-runtime.test.ts > with -c engineeringAgents=true > the learning loop (a run's retrospective, lambda/engineering/learning/) > grants the agents' own model (Fable 5.2) by default, priced by the runtime's defaults (7.614.00) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 89 skipped (90)
```

```
 ✓ lib/stacks/engineering-runtime.test.ts > with -c engineeringAgents=true > the learning loop (a run's retrospective, lambda/engineering/learning/) > grants the agents' own model (Fable 5.2) by default, priced by the runtime's defaults (7.614.00) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 89 skipped (90)
```

```
 ✓ lib/stacks/engineering-runtime.test.ts > with -c engineeringAgents=true > the learning loop (a run's retrospective, lambda/engineering/learning/) > grants the agents' own model (Fable 5.2) by default, priced by the runtime's defaults (7.614.00) 4ms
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
