---
item: 7.616.00
test: voc-datalake/frontend/src/pages/Agents/useRunModelOffer.test.ts::useRunModelOffer > passes on the listing's held models and mode (7.616.00), none and unknown where it names neither
digest: a93b9b86b2c12decc3de441e80e7687f2ca68fd7d8642b69cb20140c7ff780ba
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 956c28fc7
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

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/useRunModelOffer.test.ts -t '^useRunModelOffer > passes on the listing'"'"'s held models and mode \(7\.616\.00\), none and unknown where it names neither$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The run dialogs' offer drops the held models.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts b/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
--- a/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
+++ b/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
@@ -50,5 +50,5 @@
   if (read.data === undefined) return { harness: 'any', enabled: null, check: null, refused: {}, retentionMode: 'unknown' }
   const harness = runHarness(Object.values(read.data.runsOn))
   return { harness, enabled: read.data.enabled, check: harness === 'native' || harness === 'mixed' ? read.data.enabled : null,
-    refused: read.data.refused, retentionMode: read.data.retentionMode }
+    refused: {}, retentionMode: read.data.retentionMode } // voc-eval break
 }
```

## Red

```
     × passes on the listing's held models and mode (7.616.00), none and unknown where it names neither 68ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > passes on the listing's held models and mode (7.616.00), none and unknown where it names neither
AssertionError: expected [ {}, 'inherit' ] to strictly equal [ { …(1) }, 'inherit' ]
- Expected
+ Received
-   {
-     "global.anthropic.claude-fable-5-2": "held for retention",
-   },
+   {},
 ❯ src/pages/Agents/useRunModelOffer.test.ts:60:78
```

## Green

After `useRunModelOffer.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > passes on the listing's held models and mode (7.616.00), none and unknown where it names neither 117ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > passes on the listing's held models and mode (7.616.00), none and unknown where it names neither 117ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > passes on the listing's held models and mode (7.616.00), none and unknown where it names neither 121ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Passes on the listing's held models and mode (7.616.00), none and unknown where it names neither.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the run dialogs' offer drops the held models), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
