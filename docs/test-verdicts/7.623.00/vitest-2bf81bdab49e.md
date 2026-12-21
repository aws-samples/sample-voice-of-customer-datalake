---
item: 7.623.00
test: voc-datalake/lib/utils/model-check-enforce.test.ts::-c modelCheckEnforce > a value that is not a boolean fails the synth by name
digest: 6cbb67939ccdb7c159a35e5110c7325f8bdaf1ebdb2771593efa488849d8cf3d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: b737a8ada2cba6f5487fe5806c9c6a3db1b48354
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The pickers' API, the model resolution and every model call read 7.618.00's model check: the lists hold only the models the deployment can call, and the data path is never refused by the check, only…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/utils/model-check-enforce.test.ts -t '^-c modelCheckEnforce > a value that is not a boolean fails the synth by name$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A non-boolean `modelCheckEnforce` value fails the synth naming `modelCheckEnforced` instead of the flag that was set. In the scratch tree:

```diff
--- a/voc-datalake/lib/utils/model-check-enforce.ts
+++ b/voc-datalake/lib/utils/model-check-enforce.ts
@@ -24,1 +24,1 @@
-  return booleanContextFlag(raw, MODEL_CHECK_ENFORCE_CONTEXT_KEY, true, `Use -c ${MODEL_CHECK_ENFORCE_CONTEXT_KEY}=true|false.`);
+  return booleanContextFlag(raw, 'modelCheckEnforced', true, `Use -c ${MODEL_CHECK_ENFORCE_CONTEXT_KEY}=true|false.`);
```

## Red

```
 ❯ lib/utils/model-check-enforce.test.ts (7 tests | 1 failed | 6 skipped) 7ms
   ❯ -c modelCheckEnforce (7)
     × a value that is not a boolean fails the synth by name 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 6 skipped (7)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/utils/model-check-enforce.test.ts > -c modelCheckEnforce > a value that is not a boolean fails the synth by name
AssertionError: expected [Function] to throw error including 'Unrecognized modelCheckEnforce contex…' but got 'Unrecognized modelCheckEnforced conte…'
Expected: "Unrecognized modelCheckEnforce context value: "off""
Received: "Unrecognized modelCheckEnforced context value: "off". Use -c modelCheckEnforce=true|false."
 ❯ lib/utils/model-check-enforce.test.ts:43:49
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/utils/model-check-enforce.test.ts > -c modelCheckEnforce > a value that is not a boolean fails the synth by name 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ lib/utils/model-check-enforce.test.ts > -c modelCheckEnforce > a value that is not a boolean fails the synth by name 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ lib/utils/model-check-enforce.test.ts > -c modelCheckEnforce > a value that is not a boolean fails the synth by name 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a non-boolean `modelCheckEnforce` value fails the synth naming `modelCheckEnforced` instead of the flag that was set).
- **real_path**: it drives the product's own code (model-check-enforce.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
