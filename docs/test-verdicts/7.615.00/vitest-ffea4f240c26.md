---
item: 7.615.00
test: voc-datalake/frontend/src/api/engineeringKiroApi.test.ts::engineeringKiroApi > holds a key to its shape, as the server does: 16 to 4096 printable characters, no space
digest: 5954e3e96a2c82385cdbe897bc89ad15b9e3d94cebdc37450f10e9c6448f2f85
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/engineeringKiroApi.test.ts -t '^engineeringKiroApi > holds a key to its shape, as the server does: 16 to 4096 printable characters, no space$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

A key past 4096 characters is taken. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/api/engineeringKiroApi.ts
+++ b/voc-datalake/frontend/src/api/engineeringKiroApi.ts
@@ -46,1 +46,1 @@
-export const KIRO_KEY = /^[!-~]{16,4096}$/u
+export const KIRO_KEY = /^[!-~]{16,}$/u
```

## Red

```
 ❯ src/api/engineeringKiroApi.test.ts (6 tests | 1 failed | 5 skipped) 7ms
   ❯ engineeringKiroApi (6)
     × holds a key to its shape, as the server does: 16 to 4096 printable characters, no space 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/api/engineeringKiroApi.test.ts > engineeringKiroApi > holds a key to its shape, as the server does: 16 to 4096 printable characters, no space
AssertionError: expected [ true, false, false, true ] to strictly equal [ true, false, false, false ]
- Expected
+ Received
-   false,
+   true,
 ❯ src/api/engineeringKiroApi.test.ts:61:8
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/api/engineeringKiroApi.test.ts > engineeringKiroApi > holds a key to its shape, as the server does: 16 to 4096 printable characters, no space 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/api/engineeringKiroApi.test.ts > engineeringKiroApi > holds a key to its shape, as the server does: 16 to 4096 printable characters, no space 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/api/engineeringKiroApi.test.ts > engineeringKiroApi > holds a key to its shape, as the server does: 16 to 4096 printable characters, no space 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a key past 4096 characters is taken).
- **real_path**: it drives the product's own code (engineeringKiroApi.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its `toStrictEqual` gets `true` for the 4097-character key.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
