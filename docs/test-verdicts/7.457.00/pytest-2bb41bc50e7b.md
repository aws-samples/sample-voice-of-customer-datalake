---
item: 7.457.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py::test_a_dry_run_counts_the_rows_and_writes_nothing
digest: e2c089563c5ce491187f38de1ba48d0fe758673feb10dc9f3b6b4b720c733a8c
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

category_access's M2 step: default takes a copy of the deployment's category restrictions (the owner's choice (a)).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py::test_a_dry_run_counts_the_rows_and_writes_nothing
```

## Break

(Refitted to the code as it is now, the same rule: a deployment restriction naming sources is left out of category_access's copy (never placed among the step's family rows), so the dry run counts one row, not two.) In `voc-datalake/scripts/workspaces/migrate_copy.py`, `(nothing)` became `'category_access': lambda item: item if 'sources' not in item else (_ for _ in ()).throw(copier.ItemRefused('category_access', 'voc_eval3')),  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 81c410e7d..1e0dfcbd2 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2666,7 +2666,7 @@ def _family_rows(items: Iterable[Mapping[str, Any]], table: str, names: Sequence
         # The owner attributes too: a row its form says belongs to a workspace by one is never the deployment's.
         form = m1.families.classify(table, str(item.get(partition, '')), str(item.get(sort[0], '')) if sort else '',
                                     {name: item.get(name) for name in owners})
-        if form is not None and form.family in found:
+        if form is not None and form.family in found and not (form.family == 'category_access' and 'sources' in item):  # voc-eval3 break
             found[form.family].append(item)
     return found
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______________ test_a_dry_run_counts_the_rows_and_writes_nothing _______________
voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py:55: in test_a_dry_run_counts_the_rows_and_writes_nothing
    assert (report['status'], report['outcome'], report['families']['category_access']) == ('ready', 'would_copy', 2)
E   AssertionError: assert ('ready', 'would_copy', 1) == ('ready', 'would_copy', 2)
E     
E     At index 2 diff: 1 != 2
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,545+0000","service":"test-shared","workspace_id":"ws_01M9JFJY0XGM89ZDQGCYK16H7J"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py::test_a_dry_run_counts_the_rows_and_writes_nothing
============================== 1 failed in 0.70s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py .   [100%]

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py .   [100%]

============================== 1 passed in 0.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py .   [100%]

============================== 1 passed in 0.67s ===============================
```

## Reasons

`test_a_dry_run_counts_the_rows_and_writes_nothing`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
