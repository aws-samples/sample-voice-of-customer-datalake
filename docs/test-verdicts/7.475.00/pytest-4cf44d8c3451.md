---
item: 7.475.00
test: voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_m2s_record_keys_are_the_ones_the_check_reads
digest: d4500aa90713f1cad81956d8930d88cbea434a2e7ec2cee0a27fc0a2d75aaf8d
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

Default's own whole-source erasure: a route past the move for erasing one of default's sources.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_m2s_record_keys_are_the_ones_the_check_reads
```

## Break

In `voc-datalake/lambda/shared/platform_workspaces.py`, `CREATE_DEFAULT_STEP: Final = 'create-default'` became `CREATE_DEFAULT_STEP: Final = 'create_default'  # voc-eval3 break`. In my scratch tree at train 30's frozen sha (5a86bab0d) with the landing fix staged (tree ad970e4a, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -247,7 +247,7 @@
 #: M2's run records in voc-aggregates, and the create-default step's (LOCKSTEP with scripts/workspaces/migrate_copy.py
 #: ``MIGRATION_RUNS_PARTITION``, ``CREATE_DEFAULT`` and ``CREATED``: test_default_whole_source_erasure.py).
 MIGRATION_RUNS_PARTITION: Final = 'MIGRATION#runs'
-CREATE_DEFAULT_STEP: Final = 'create-default'
+CREATE_DEFAULT_STEP: Final = 'create_default'  # voc-eval3 break
 CREATED_OUTCOME: Final = 'created'
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______________ test_m2s_record_keys_are_the_ones_the_check_reads _______________
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:247: in test_m2s_record_keys_are_the_ones_the_check_reads
    assert (script.MIGRATION_RUNS_PARTITION, script.CREATE_DEFAULT, script.CREATED) == (
E   AssertionError: assert ('MIGRATION#r...t', 'created') == ('MIGRATION#r...t', 'created')
E     
E     At index 1 diff: 'create-default' != 'create_default'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_m2s_record_keys_are_the_ones_the_check_reads
============================== 1 failed in 0.18s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.14s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.13s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.13s ===============================
```

## Reasons

LOCKSTEP: shared/platform_workspaces.py reads what scripts/workspaces/migrate_copy.py writes. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
