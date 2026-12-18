---
item: 7.209.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_end_after_the_approval_draft_drafts_no_second_version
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_end_after_the_approval_draft_drafts_no_second_version
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

The run's `TENETSRUN#` row is not written with a draft (the once-per-run claim skipped).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/tenets.py b/voc-datalake/lambda/engineering/knowledge/tenets.py
--- a/voc-datalake/lambda/engineering/knowledge/tenets.py
+++ b/voc-datalake/lambda/engineering/knowledge/tenets.py
@@ -265,7 +265,7 @@
                              'version': {'N': str(version)}, 'event': {'S': 'drafted'}, 'by': {'S': author.id},
                              'at': {'S': at}, 'run_id': {'S': run_id}}, self.table),
             ]
-            if run_id:
+            if False:
                 items.append(create_only({**repo_key(ws, connection, f'{RUN_PREFIX}{run_id}'),
                                           'version': {'N': str(version)}, 'at': {'S': at}}, self.table))
             _held_to_the_grant(items)
```

## Red

```
________ test_the_end_after_the_approval_draft_drafts_no_second_version ________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py:70: in test_the_end_after_the_approval_draft_drafts_no_second_version
    assert _draft(client, at_approval=False) == KEPT
E   AssertionError: assert 'drafted' == 'kept'
E     
E     - kept
E     + drafted
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_end_after_the_approval_draft_drafts_no_second_version
============================== 1 failed in 0.89s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_end_after_the_approval_draft_drafts_no_second_version
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

## Reasons

- **Tests the item.** The run's later end, after the approval draft, drafts no second version.
- **Real path.** The real `draft_tenets` over the suite's moto engineering table and a fake workspace bucket, the store edges.
- **Not a tautology.** The expected outcomes and versions are literals of the test and the module's constants, not values a break computes.
- **Fails on the break.** With no claim, the end drafts version 2 (line 70).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a): the test's file or a test file it imports from changed (7.216.00's new tests and helpers), which moved its digest; this test's body unchanged. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.209.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
