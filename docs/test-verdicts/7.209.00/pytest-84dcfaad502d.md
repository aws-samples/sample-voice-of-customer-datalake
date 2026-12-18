---
item: 7.209.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_an_active_run_is_not_drafted_at_approval
digest: f8113b0cb23ad5afe790eb423dda0bd4fe8d767cbfacf7bbc6314e3c4fc10716
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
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

An Understand run's recorded tenets are drafted at its approval step, beside its packs (the runtime's `draft_pack` action, `at_approval`), so its approver has tenets to accept: a run waiting at its flow's decision point counts, an active run or one waiting at another point does not, an ended run still takes the ended path, and once per run (its `TENETSRUN#` row), so the later end drafts nothing more. A Tenets flow with no approval step drafts at its end as before, and a failed tenets draft never stops the packs'.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_an_active_run_is_not_drafted_at_approval
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

`waiting_meta` answers any run's META, whatever its status or decision point. (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -345,8 +345,6 @@
     supervisor's ``TableRunControl`` hands the draft on only from the flow's approval step); None otherwise, read
     again here, since a Resume or a Stop may land between the hand-on and this read."""
     meta = get_row(client, table, {'pk': {'S': run_pk(WORKSPACE, run_id)}, 'sk': {'S': 'META'}})
-    if meta is None or string_attr(meta, 'status') != 'needs_human':
-        return None
-    return meta if flow_step(string_attr(meta, 'needs_human')) else None
+    return meta
 
 
```

## Red

```
________________ test_an_active_run_is_not_drafted_at_approval _________________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py:94: in test_an_active_run_is_not_drafted_at_approval
    assert _draft(client, at_approval=True) == NOT_ENDED
E   AssertionError: assert 'drafted' == 'not_ended'
E     
E     - not_ended
E     + drafted
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_an_active_run_is_not_drafted_at_approval
============================== 1 failed in 0.85s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_an_active_run_is_not_drafted_at_approval
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

## Reasons

- **Tests the item.** An active run is not drafted at approval.
- **Real path.** The real `draft_tenets` over the suite's moto engineering table and a fake workspace bucket, the store edges.
- **Not a tautology.** The expected outcomes and versions are literals of the test and the module's constants, not values a break computes.
- **Fails on the break.** With any META answered, the active run is drafted (line 94).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a): the test's file or a test file it imports from changed (7.216.00's new tests and helpers), which moved its digest; this test's body unchanged. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.209.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
