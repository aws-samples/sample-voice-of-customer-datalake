---
item: 7.368.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_a_memory_naming_another_index_refuses_the_step[True-an-unknown-status]
digest: 72d9ec7ee17598c0f6ce22f049a19e4b8c5e0a54d67fdde40051a9eeae2122ec
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the memory (#3 of the M2 split).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_a_memory_naming_another_index_refuses_the_step[True-an-unknown-status]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 9's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f926448db.

## Break

A company memory in an unknown status partition is copied.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2024,7 +2024,7 @@
         raise copier.ItemRefused('memory', UNKNOWN_STATUS_INDEX)
     if is_memory and source != COMPANY_MEMORY_PK and not source.startswith(PERSONAL_MEMORY_PREFIX):
         raise copier.ItemRefused('memory', UNLISTED_PARTITION)
-    if source == COMPANY_MEMORY_PK and tail is not None and tail not in COMPANY_STATUS_INDEXES:
+    if False:
         raise copier.ItemRefused('memory', UNKNOWN_STATUS_INDEX)
     # A person's memory sits in the status index only with both its keys (gsi1sk, its rank, too), and its partition
     # names its owner: without either, default's hard delete would never find the copy.
```

## Red

```
_ test_a_memory_naming_another_index_refuses_the_step[True-an-unknown-status] __
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_memory.py:126: in test_a_memory_naming_another_index_refuses_the_step
    _assert_refused(script, deployment, row, 'unknown_status_index', apply=apply)
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_memory.py:68: in _assert_refused
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'memory')
E   AssertionError: assert ('refused', '...ch', 'memory') == ('refused', '...ex', 'memory')
E     
E     At index 1 diff: 'memory_id_mismatch' != 'unknown_status_index'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_a_memory_naming_another_index_refuses_the_step[True-an-unknown-status]
============================== 1 failed in 1.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_a_memory_naming_another_index_refuses_the_step[True-an-unknown-status]
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 1.13s ===============================
```

## Reasons

- **Tests the item.** A memory naming another index refuses the step.
- **Real path.** The real copy step (`scripts/workspaces/migrate_copy.py`, its engine migration_copy.py and the family table) over moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, counts and refusal codes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a company memory in an unknown status partition is copied), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/238 on voc-lead's train 9 as 7.368.00 (at f926448db, tree 72706d64), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries moved this test's digest and the code the recorded break changed): the break remade on today's code (the same change to the same line), red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/240 on voc-lead's train 11 (at 1454d1a9e) as 7.368.00: 7.376.00's follow-ups changed this file, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the files as they are now.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.368.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.368.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.368.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.368.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.368.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
