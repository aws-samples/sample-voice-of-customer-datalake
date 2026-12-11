---
item: 7.516.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py::test_the_dry_run_refuses_a_one_digest_record_by_the_steps_name
digest: 95123d2c3d9c07a50759be550b48ac33e710772f95f29a4a266a49957eac2b74
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py::test_the_dry_run_refuses_a_one_digest_record_by_the_steps_name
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

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_the_dry_run_refuses_a_one_digest_record_by_the_steps_name ________
voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py:50: in test_the_dry_run_refuses_a_one_digest_record_by_the_steps_name
    _refused_by_name(script, copied, apply=False)
voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py:43: in _refused_by_name
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'plugin_differs', 'plugins')
E   AssertionError: assert ('ready', None, None) == ('refused', '...s', 'plugins')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,571+0000","service":"test-shared","workspace_id":"ws_01M9JFJY1Q3E4BTSASQ7YKSR48"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py::test_the_dry_run_refuses_a_one_digest_record_by_the_steps_name
============================== 1 failed in 1.23s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py . [100%]

============================== 1 passed in 1.22s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py . [100%]

============================== 1 passed in 1.22s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py . [100%]

============================== 1 passed in 1.18s ===============================
```

## Reasons

`test_the_dry_run_refuses_a_one_digest_record_by_the_steps_name`: as its name says. Real path: M2's and M3's plugins step (scripts/workspaces/migrate_copy.py) over moto's tables and parameters through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as a fix: with its own change reverted (commit 03ee5260a in reverse) the two refusal tests fail on the bug itself, migration_digests' bare ValueError, inside the code; so each is also red at its own assertion on the break above (the refusal skipped quietly: the step goes on 'ready'). The guard (outside the delta) is green on the revert, as it must be, and red on a break of its own (M2 reading the step's records).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
