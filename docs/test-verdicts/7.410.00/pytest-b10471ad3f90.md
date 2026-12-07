---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_registry_row_changed_since_its_copy_is_the_migrations_own_and_counted_changed
digest: 9658127a46498196946c6b87772c5a489c6b5a05a343b4738b48f94f4f5246ad
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: a2c912d0554c7f5fe37f77345fa5c3a9979cb2fa
tree: 80f07eda920e787a1b18f19533501e48bfb1c330
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the review links (the voc-projects wave, P3): each deployment review link and its registry row into default, the registry row put first.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_registry_row_changed_since_its_copy_is_the_migrations_own_and_counted_changed
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `counts.listed += done.put; counts.listed_already += done.already` became `counts.listed += done.already; counts.listed_already += done.put`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index af9384bfa..3791135ce 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1353,8 +1353,8 @@ def _registry_writes(store: Store) -> dict[str, Callable[[Mapping[str, Any]], An
 
 
 def _count_registered(counts: copier.Counts, done: copier.Registered) -> None:
-    counts.listed += done.put
-    counts.listed_already += done.already
+    counts.listed += done.already
+    counts.listed_already += done.put
 
 
 def _register_library(store: Store, ws: str, at: str, rows: Sequence[Mapping[str, Any]],
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_registry_row_changed_since_its_copy_is_the_migrations_own_and_counted_changed _
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:198: in test_a_registry_row_changed_since_its_copy_is_the_migrations_own_and_counted_changed
    assert (report['outcome'], counts['changed'], counts['listed_already']) == ('copied', 1, 1)
E   AssertionError: assert ('copied', 1, 0) == ('copied', 1, 1)
E     
E     At index 2 diff: 0 != 1
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_registry_row_changed_since_its_copy_is_the_migrations_own_and_counted_changed
=================== 4 failed, 699 passed in 70.19s (0:01:10) ===================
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

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 1.00s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 2.20s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 2.24s ===============================
```

## Reasons

A rerun after the deployment's registry row changed finds default's the migration's own copy: registered as there, and the Scan counts it changed (M3's delta), never a stop. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
