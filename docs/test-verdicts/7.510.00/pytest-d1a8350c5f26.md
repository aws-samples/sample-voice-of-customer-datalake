---
item: 7.510.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_the_plugins_records_read_as_before
digest: 4d8efddcefe8001191906383cb97c66f5aef45eafaac9ca54fc37fc92f47ad7c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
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

Train 32's deferred nits on 7.488.00 and 7.489.00: every call of migration_digests names the family a one-digest record belongs to, and record_key's docstring names every step that…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_the_plugins_records_read_as_before
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `for name in ('digests', 'targets'):` became `for name in ('digests',):  # voc-eval3 break`. In my scratch tree at train 36's frozen sha (ec9a1890a, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -806,7 +806,7 @@
     for a step with no one-digest record (the plugins'), where one is a ``ValueError``, never filed under a family."""
     found: dict[str, set[str]] = {}
     for row in rows:
-        for name in ('digests', 'targets'):
+        for name in ('digests',):  # voc-eval3 break
             for family, digest in (row.get(name) or {}).items():
                 found.setdefault(str(family), set()).add(str(digest))
         for family, digests in (row.get(PUT_BEFORE) or {}).items():
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___________________ test_the_plugins_records_read_as_before ____________________
voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py:39: in test_the_plugins_records_read_as_before
    assert script.migration_digests(rows, single=None) == {'github_issues': frozenset({'p0', 'p1', 'p2'}),
E   AssertionError: assert {'github_issu...{'p0', 'p1'})} == {'github_issu...enset({'w1'})}
E     
E     Differing items:
E     {'github_issues': frozenset({'p0', 'p1'})} != {'github_issues': frozenset({'p0', 'p1', 'p2'})}
E     Right contains 1 more item:
E     {'webscraper': frozenset({'w1'})}
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_the_plugins_records_read_as_before
============================== 1 failed in 0.42s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py . [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py . [100%]

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py . [100%]

============================== 1 passed in 0.37s ===============================
```

## Reasons

`test_the_plugins_records_read_as_before`: as its name says. Real path: M3's delta digests readers (scripts/workspaces/migrate_copy.py migration_digests, put_before, record_key) on the records the test builds; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
