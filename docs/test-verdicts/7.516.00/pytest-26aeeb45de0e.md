---
item: 7.516.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py::test_the_apply_refuses_a_one_digest_record_by_the_steps_name_under_the_lock
digest: 12e445e2de006c48627dd413dc40c9b54186f90bf411ea2bcaa9e09beb5d3cc9
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The plugins step's named refusal for a one-digest record among its records (voc-lead's deferred finding on 7.510.00): M3's delta stops by the step's own refusal, never a bare ValueError.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py::test_the_apply_refuses_a_one_digest_record_by_the_steps_name_under_the_lock
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `raise copier.FamilyDiffers(PLUGINS)  # named by the step, as a stray name: the row's digest never echoed` became `rows = [row for row in rows if not row.get('digest')]  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -918,7 +918,7 @@
     key = store.migration_key(ws, False)
     rows = _step_rows(store, ws, PLUGINS_RECORD_SK)
     if any(row.get('digest') for row in rows):
-        raise copier.FamilyDiffers(PLUGINS)  # named by the step, as a stray name: the row's digest never echoed
+        rows = [row for row in rows if not row.get('digest')]  # voc-eval3 break
     recorded, known = migration_digests(rows, single=None), migration_key_digests(rows)
     own_sk = record_key(ws, PLUGINS_RECORD_SK, store.delta)['sk']
     this_pass = next((row for row in rows if store.delta and row['sk'] == own_sk), {})
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_the_apply_refuses_a_one_digest_record_by_the_steps_name_under_the_lock __
voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py:55: in test_the_apply_refuses_a_one_digest_record_by_the_steps_name_under_the_lock
    _refused_by_name(script, copied, apply=True)
voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py:43: in _refused_by_name
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'plugin_differs', 'plugins')
E   AssertionError: assert ('ready', None, None) == ('refused', '...s', 'plugins')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py::test_the_apply_refuses_a_one_digest_record_by_the_steps_name_under_the_lock
========================= 2 failed, 1 passed in 1.68s ==========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py . [100%]

============================== 1 passed in 1.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py . [100%]

============================== 1 passed in 1.25s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py . [100%]

============================== 1 passed in 1.32s ===============================
```

## Reasons

Under the lock (``_held_or_stopped``'s ``differs``), before anything is written. Real path: M2's and M3's plugins step (scripts/workspaces/migrate_copy.py) over moto's tables and parameters through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as a fix: with its own change reverted (commit 03ee5260a in reverse) the two refusal tests fail on the bug itself, migration_digests' bare ValueError, inside the code; so each is also red at its own assertion on the break above (the refusal skipped quietly: the step goes on 'ready'). The guard (outside the delta) is green on the revert, as it must be, and red on a break of its own (M2 reading the step's records).
