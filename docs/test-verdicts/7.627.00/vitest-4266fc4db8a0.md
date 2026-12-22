---
item: 7.627.00
test: voc-datalake/lib/stacks/voice-relay.test.ts::voice personas on: the relay > invokes the Claude allowlist for its citations through the shared model policies, which also hold the deployment's own models: invoke only (7.627.00)
digest: 4de918f62bf01bdbf032b5839a4241331c0472d66f8fd19b29d1e12ed4ca433c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 30e8fe5f733fa6d349793a5936af605babfc3928
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/voice-relay.test.ts -t '^voice personas on: the relay > invokes the Claude allowlist for its citations through the shared model policies, which also hold the deployment'"'"'s own models: invoke only \(7\.627\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix, and voc-mp-e's voice items 4 and 5) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

The relay role gets the streaming Claude grant, which adds bedrock:InvokeModelWithResponseStream beyond invoke only. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/voice-relay.ts
+++ b/voc-datalake/lib/stacks/voice-relay.ts
@@ -170,1 +170,1 @@
-    grantClaudeModels(role, 'invoke');
+    grantClaudeModels(role, 'stream');
```

## Red

```
 ❯ lib/stacks/voice-relay.test.ts (23 tests | 1 failed | 22 skipped) 624ms
   ❯ voice personas on: the relay (10)
     × invokes the Claude allowlist for its citations through the shared model policies, which also hold the deployment's own models: invoke only (7.627.00) 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 22 skipped (23)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/voice-relay.test.ts > voice personas on: the relay > invokes the Claude allowlist for its citations through the shared model policies, which also hold the deployment's own models: invoke only (7.627.00)
AssertionError: expected [ [], [], [ …(2) ] ] to strictly equal [ [], [], [ 'bedrock:InvokeModel' ] ]
- Expected
+ Received
+     "bedrock:InvokeModelWithResponseStream",
 ❯ lib/stacks/voice-relay.test.ts:170:66
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/voice-relay.test.ts > voice personas on: the relay > invokes the Claude allowlist for its citations through the shared model policies, which also hold the deployment's own models: invoke only (7.627.00) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ lib/stacks/voice-relay.test.ts > voice personas on: the relay > invokes the Claude allowlist for its citations through the shared model policies, which also hold the deployment's own models: invoke only (7.627.00) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ lib/stacks/voice-relay.test.ts > voice personas on: the relay > invokes the Claude allowlist for its citations through the shared model policies, which also hold the deployment's own models: invoke only (7.627.00) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (voice personas: the person's language, no tool-shaped captions, the persona's voice and a turn's citations after it)'s rules, the one the break above breaks (the relay role gets the streaming Claude grant, which adds bedrock:InvokeModelWithResponseStream beyond invoke only).
- **real_path**: it drives the product's own code (voice-relay.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
