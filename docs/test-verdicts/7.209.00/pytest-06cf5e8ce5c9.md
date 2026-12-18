---
item: 7.209.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_a_run_with_no_approval_step_keeps_its_draft_at_the_end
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_a_run_with_no_approval_step_keeps_its_draft_at_the_end
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

The ended run's META is never read (the ended path dropped).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/tenets_end.py b/voc-datalake/lambda/engineering/runtime/tenets_end.py
--- a/voc-datalake/lambda/engineering/runtime/tenets_end.py
+++ b/voc-datalake/lambda/engineering/runtime/tenets_end.py
@@ -85,7 +85,7 @@
 def _draft(run_id: str, *, client: Any, table: str, workspace: Any, store: Any, at_approval: bool = False) -> str:
     from engineering.knowledge.store import Actor, PackError
 
-    meta = ended_meta(client, table, run_id)
+    meta = None
     if meta is None and at_approval:
         # (here, not at the top: the end's own path never needs the packs' module)
         from engineering.runtime.understand_end import waiting_meta
```

## Red

```
_________ test_a_run_with_no_approval_step_keeps_its_draft_at_the_end __________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py:108: in test_a_run_with_no_approval_step_keeps_its_draft_at_the_end
    assert _draft(client, at_approval=False) == DRAFTED
E   AssertionError: assert 'not_ended' == 'drafted'
E     
E     - drafted
E     + not_ended
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_a_run_with_no_approval_step_keeps_its_draft_at_the_end
============================== 1 failed in 0.89s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_a_run_with_no_approval_step_keeps_its_draft_at_the_end
============================== 1 passed in 0.83s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

## Reasons

- **Tests the item.** A run whose flow has no approval step (the Tenets flow) is still drafted at its end. A guard: green before this release as well.
- **Real path.** The real `draft_tenets` over the suite's moto engineering table and a fake workspace bucket, the store edges.
- **Not a tautology.** The expected outcomes and versions are literals of the test and the module's constants, not values a break computes.
- **Fails on the break.** With the ended path dropped, nothing is drafted (line 108).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a): the test's file or a test file it imports from changed (7.216.00's new tests and helpers), which moved its digest; this test's body unchanged. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.209.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
