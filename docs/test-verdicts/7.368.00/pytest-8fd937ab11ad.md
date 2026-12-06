---
item: 7.368.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_a_memory_in_a_partition_defaults_delete_never_reads_refuses_the_step[a-status-partition]
digest: 431329084b3a461fbb16653c5da91c0f9b73c117ce8293a51487f44aa49ae422
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 98abe1c1168fd71cfcd6df4c9f2e7b138fbace20
tree: 4e627c849a6d1de034618ed492ec5762aad55473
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_a_memory_in_a_partition_defaults_delete_never_reads_refuses_the_step[a-status-partition]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 9's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f926448db.

## Break

A memory in a MEM# partition default's delete never reads is copied.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -820,7 +820,7 @@
     is_memory = source.startswith(MEMORY_PK_PREFIX)
     if tail is not None and (not is_memory or not tail.startswith(MEMORY_STATUS_INDEX)):
         raise copier.ItemRefused('memory', UNKNOWN_STATUS_INDEX)
-    if is_memory and source != COMPANY_MEMORY_PK and not source.startswith(PERSONAL_MEMORY_PREFIX):
+    if False:
         raise copier.ItemRefused('memory', UNLISTED_PARTITION)
     if source == COMPANY_MEMORY_PK and tail is not None and tail not in COMPANY_STATUS_INDEXES:
         raise copier.ItemRefused('memory', UNKNOWN_STATUS_INDEX)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_memory_in_a_partition_defaults_delete_never_reads_refuses_the_step[a-status-partition] _
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py:148: in test_a_memory_in_a_partition_defaults_delete_never_reads_refuses_the_step
    _assert_refused(script, deployment, row, 'unlisted_partition')
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py:68: in _assert_refused
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'memory')
E   AssertionError: assert ('ready', None, None) == ('refused', '...on', 'memory')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-06 12:00:00,493+0000","service":"test-shared","workspace_id":"ws_01M95KKAZ9ZX649XT7QDP7M5A0"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_a_memory_in_a_partition_defaults_delete_never_reads_refuses_the_step[a-status-partition]
============================== 1 failed in 0.67s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_memory.py .            [100%]

============================== 1 passed in 0.65s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_memory.py .            [100%]

============================== 1 passed in 0.56s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_memory.py .            [100%]

============================== 1 passed in 0.61s ===============================
```

## Reasons

- **Tests the item.** A memory in a partition defaults delete never reads refuses the step.
- **Real path.** The real copy step (`scripts/workspaces/migrate_copy.py`, its engine migration_copy.py and the family table) over moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, counts and refusal codes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a memory in a MEM# partition default's delete never reads is copied), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/238 on voc-lead's train 9 as 7.368.00 (at f926448db, tree 72706d64), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
