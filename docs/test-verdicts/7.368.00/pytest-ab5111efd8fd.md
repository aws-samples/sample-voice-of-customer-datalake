---
item: 7.368.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_a_memory_naming_another_index_refuses_the_step[True-an-unknown-status]
digest: e1a866f7a1a8462cd6b3a84f5d2f3580f0fbb1e0d135e6f330388db0ca270ea7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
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
@@ -1811,7 +1811,7 @@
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py:126: in test_a_memory_naming_another_index_refuses_the_step
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py:68: in _assert_refused
E   AssertionError: assert ('refused', '...ch', 'memory') == ('refused', '...ex', 'memory')
E     
E     At index 1 diff: 'memory_id_mismatch' != 'unknown_status_index'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_a_memory_naming_another_index_refuses_the_step[True-an-unknown-status]
========================= 1 failed, 1 warning in 0.89s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py .            [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py .            [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py .            [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
