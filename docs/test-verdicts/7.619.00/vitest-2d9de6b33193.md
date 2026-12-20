---
item: 7.619.00
test: voc-datalake/lib/utils/exact-grants.test.ts::applyExactGrants > a policy document another aspect writes at synthesis is wrapped after it (the READONLY priority, 7.619.00)
digest: ce9d1188d9a85ebadc24e9e5315664c86fd0c36546c9f4bc1ea415549c57716b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: d127bfa7cfe6f8d85747997b9885d2978e8e367a
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/utils/exact-grants.test.ts -t '^applyExactGrants > a policy document another aspect writes at synthesis is wrapped after it \(the READONLY priority, 7\.619\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d127bfa7c with voc-mp-d's two 7.619.00 hand-overs and voc-mp-g's exact-grants hand-over and engineering cases applied, unstaged) at d127bfa7cfe6f8d85747997b9885d2978e8e367a (tree b604a50a), the gate's own pinned command. The author's tree was not edited.

## Break

The exact grants' aspect runs at MUTATING priority: another aspect that writes a policy's document anew after it leaves its wildcards unwrapped. In the scratch tree:

```diff
--- a/voc-datalake/lib/utils/exact-grants.ts
+++ b/voc-datalake/lib/utils/exact-grants.ts
@@ -343,1 +343,1 @@
-  Aspects.of(scope).add({ visit: wrapIdentityPolicy }, { priority: AspectPriority.READONLY });
+  Aspects.of(scope).add({ visit: wrapIdentityPolicy }, { priority: AspectPriority.MUTATING });
```

## Red

```
 ❯ lib/utils/exact-grants.test.ts (12 tests | 1 failed | 11 skipped) 389ms
   ❯ applyExactGrants (12)
     × a policy document another aspect writes at synthesis is wrapped after it (the READONLY priority, 7.619.00) 387ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/utils/exact-grants.test.ts > applyExactGrants > a policy document another aspect writes at synthesis is wrapped after it (the READONLY priority, 7.619.00)
AssertionError: expected [ [ 's3:GetObject*' ] ] to strictly equal [ [ 's3:GetObject' ] ]
- Expected
+ Received
-     "s3:GetObject",
+     "s3:GetObject*",
 ❯ lib/utils/exact-grants.test.ts:156:81
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/utils/exact-grants.test.ts > applyExactGrants > a policy document another aspect writes at synthesis is wrapped after it (the READONLY priority, 7.619.00) 375ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/utils/exact-grants.test.ts > applyExactGrants > a policy document another aspect writes at synthesis is wrapped after it (the READONLY priority, 7.619.00) 389ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/utils/exact-grants.test.ts > applyExactGrants > a policy document another aspect writes at synthesis is wrapped after it (the READONLY priority, 7.619.00) 386ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **tests_item**: the test pins one of 7.619.00 (exact grants decided per role, their aspect's priority pinned, and the heartbeat's engineering paths)'s rules, the one the break above breaks (the exact grants' aspect runs at MUTATING priority: another aspect that writes a policy's document anew after it leaves its wildcards unwrapped).
- **real_path**: it drives the product's own code (exact-grants.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
