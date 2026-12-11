---
item: 7.209.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_packs_are_drafted_when_the_tenets_draft_fails
digest: 3d2e6ae908a23032a3cabf49f9236c1967c7cd32b6ae512f950ba32257e9c26c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An Understand run's recorded tenets are drafted at its approval step, beside its packs (the runtime's `draft_pack` action, `at_approval`), so its approver has tenets to accept: a run waiting at its flow's decision point counts, an active run or one waiting at another point does not, an ended run still takes the ended path, and once per run (its `TENETSRUN#` row), so the later end drafts nothing more. A Tenets flow with no approval step drafts at its end as before, and a failed tenets draft never stops the packs'.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_packs_are_drafted_when_the_tenets_draft_fails
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

A failed tenets draft stops the action before the packs (answered `failed`).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/handler.py b/voc-datalake/lambda/engineering/runtime/handler.py
--- a/voc-datalake/lambda/engineering/runtime/handler.py
+++ b/voc-datalake/lambda/engineering/runtime/handler.py
@@ -1392,7 +1392,8 @@
         # (a blocked step's notes may be partial, and the draft is once per run: never drafted from one)
         logger.info('engineering pack: the run is not at its approval step', extra={'run_id': run_id})
         return {'run_id': run_id, 'outcome': 'not_at_approval'}
-    draft_tenets_at_end(run_id, at_approval=True)   # (never raises; what came of it is logged)
+    if draft_tenets_at_end(run_id, at_approval=True) == 'failed':
+        return {'run_id': run_id, 'outcome': 'failed'}
     drafts = draft_pack_at_end(run_id, remaining_ms=_remaining_ms, at_approval=True)
     return {'run_id': run_id, 'outcome': drafts.outcome}
 
```

## Red

```
____________ test_the_packs_are_drafted_when_the_tenets_draft_fails ____________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py:150: in test_the_packs_are_drafted_when_the_tenets_draft_fails
    assert handler.draft_pack_action({'run_id': UNDERSTAND_RUN}) == {'run_id': UNDERSTAND_RUN, 'outcome': 'drafted'}
E   AssertionError: assert {'run_id': '0...me': 'failed'} == {'run_id': '0...e': 'drafted'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'outcome': 'failed'} != {'outcome': 'drafted'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_packs_are_drafted_when_the_tenets_draft_fails
============================== 1 failed in 0.39s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_packs_are_drafted_when_the_tenets_draft_fails
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.37s ===============================
```

```
============================== 1 passed in 0.37s ===============================
```

## Reasons

- **Tests the item.** The packs are drafted even when the tenets' draft fails.
- **Real path.** The real runtime `draft_pack_action` over the suite's moto table and bucket, the approval-step check patched to say where the run waits.
- **Not a tautology.** The expected outcomes and versions are literals of the test and the module's constants, not values a break computes.
- **Fails on the break.** With the action stopped, it answers `failed`, not `drafted` (line 150).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a): the test's file or a test file it imports from changed (7.216.00's new tests and helpers), which moved its digest; this test's body unchanged. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.209.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
