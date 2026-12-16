---
item: 7.607.00
test: voc-datalake/frontend/src/pages/Agents/useRunModelOffer.test.ts::useRunModelOffer > is for both harnesses when any launchable role runs on each: never the agents a run has so far
digest: e0ce03ff0daf7ec029239d73b8dfd08e8c862c7149de8de58fcc7234cd01ef55
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 5115aaa68
tree: 434fb577fee33b55284e33da1327ae269c78df43
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan (the owner's item of 2026-12-14; train 61, voc-lead's 13:51 and 14:11).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/useRunModelOffer.test.ts -t '^useRunModelOffer > is for both harnesses when any launchable role runs on each: never the agents a run has so far$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A mixed-harness offer no longer checks an Other id against the enabled models (check null), although its native roles refuse one not enabled. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
+++ b/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
@@ -44,1 +44,1 @@
-  return { harness, enabled: read.data.enabled, check: harness === 'native' || harness === 'mixed' ? read.data.enabled : null }
+  return { harness, enabled: read.data.enabled, check: harness === 'native' ? read.data.enabled : null }  // voc-eval2 break
```

## Red

```
 ❯ src/pages/Agents/useRunModelOffer.test.ts (3 tests | 1 failed | 2 skipped) 67ms
   ❯ useRunModelOffer (3)
     × is for both harnesses when any launchable role runs on each: never the agents a run has so far 66ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > is for both harnesses when any launchable role runs on each: never the agents a run has so far
AssertionError: expected null to strictly equal [ 'global.anthropic.claude-fable-5-2' ]
- Expected:
+ Received:
 ❯ src/pages/Agents/useRunModelOffer.test.ts:27:40
     25|     await waitFor(() => { expect(every.result.current.harness).toBe('m…
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > is for both harnesses when any launchable role runs on each: never the agents a run has so far 62ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > is for both harnesses when any launchable role runs on each: never the agents a run has so far 62ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > is for both harnesses when any launchable role runs on each: never the agents a run has so far 62ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan)'s rules, the one the break above breaks (a mixed-harness offer no longer checks an Other id against the enabled models (check null), although its native roles refuse one not enabled).
- **real_path**: it drives the product's own code (useRunModelOffer.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(every.result.current.check).toStrictEqual(['global.anthropic.claude-fable-5-2'])
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 434fb577 at 5115aaa68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
