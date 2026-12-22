---
item: 7.627.00
test: voc-datalake/lib/stacks/voice-relay-settings.test.ts::the voice relay's model settings (7.627.00 (2)) > carries the EU scope and the deployment's own models when it sets them, its role granted the model
digest: daf790a7bc5ae4f1aa4bd205e62838ee57fdc0d9ef24ddb3eb3fadfd0da9d0f6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 3b39a4b4d33d91248b672dc91757d5792c076c38
tree: c1c861af27da2cf37a4eabade4265546e1938c0c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's items: a persona's avatar retries and says when it could not be made, and the document editor opens as the page alone; and 7.626.00's app store gaps closed.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/voice-relay-settings.test.ts -t '^the voice relay'"'"'s model settings \(7\.627\.00 \(2\)\) > carries the EU scope and the deployment'"'"'s own models when it sets them, its role granted the model$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (3b39a4b4d, 7.627.00, with 7.627.00 (2)'s two fixes applied, unstaged: voc-mp-e's relay settings and voc-mp-d's avatar mark) at 3b39a4b4d33d91248b672dc91757d5792c076c38 (tree c1c861af), the gate's own pinned command. The author's tree was not edited.

## Break

The relay's runtime gets no inference scope, so an EU deployment's citation call names a global model id. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/voice-relay.ts
+++ b/voc-datalake/lib/stacks/voice-relay.ts
@@ -215,1 +215,1 @@
-    ...inferenceScopeEnv(inferenceScopeOf(scope)),
+    // (the inference scope is not given)
```

## Red

```
 ❯ lib/stacks/voice-relay-settings.test.ts (3 tests | 1 failed | 2 skipped) 676ms
   ❯ the voice relay's model settings (7.627.00 (2)) (3)
     × carries the EU scope and the deployment's own models when it sets them, its role granted the model 671ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/voice-relay-settings.test.ts > the voice relay's model settings (7.627.00 (2)) > carries the EU scope and the deployment's own models when it sets them, its role granted the model
AssertionError: expected [ undefined, undefined, …(2) ] to strictly equal [ 'eu', 'false', …(2) ]
- Expected
+ Received
-   "eu",
-   "false",
+   undefined,
+   undefined,
 ❯ lib/stacks/voice-relay-settings.test.ts:60:8
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/voice-relay-settings.test.ts > the voice relay's model settings (7.627.00 (2)) > carries the EU scope and the deployment's own models when it sets them, its role granted the model 629ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/voice-relay-settings.test.ts > the voice relay's model settings (7.627.00 (2)) > carries the EU scope and the deployment's own models when it sets them, its role granted the model 628ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/voice-relay-settings.test.ts > the voice relay's model settings (7.627.00 (2)) > carries the EU scope and the deployment's own models when it sets them, its role granted the model 618ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (2) (the voice relay carries the deployment's model settings)'s rules, the one the break above breaks (the relay's runtime gets no inference scope, so an EU deployment's citation call names a global model id).
- **real_path**: it drives the product's own code (voice-relay.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
