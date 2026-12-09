---
item: 7.510.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_a_one_digest_record_where_the_caller_names_none_is_refused
digest: c6e251df2a9c7cf736db395de27aa75c4d87236d7351c9b0f6f819c300b05aa2
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: ec9a1890a73410f660affbd716c5bc69e4248fd2
tree: cb4199ab3404c268806ffe626a5d501fda623411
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_a_one_digest_record_where_the_caller_names_none_is_refused
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `if single is None:; raise ValueError('a one-digest record in a step that names no family for it'); found.setdefault(single, set()).add(str(row['digest']))` became `found.setdefault(single or DESIGN_TOOLS, set()).add(str(row['digest']))  # voc-eval3 break`. In my scratch tree at train 36's frozen sha (ec9a1890a, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -812,9 +812,7 @@
         for family, digests in (row.get(PUT_BEFORE) or {}).items():
             found.setdefault(str(family), set()).update(str(digest) for digest in digests)
         if row.get('digest'):  # a one-record step's record (the design tools', the Radar Exa key's): one digest
-            if single is None:
-                raise ValueError('a one-digest record in a step that names no family for it')
-            found.setdefault(single, set()).add(str(row['digest']))
+            found.setdefault(single or DESIGN_TOOLS, set()).add(str(row['digest']))  # voc-eval3 break
     return {family: frozenset(digests) for family, digests in found.items()}
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______ test_a_one_digest_record_where_the_caller_names_none_is_refused ________
voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py:31: in test_a_one_digest_record_where_the_caller_names_none_is_refused
    with pytest.raises(ValueError, match="a one-digest record in a step that names no family for it"):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ValueError

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_a_one_digest_record_where_the_caller_names_none_is_refused
========================= 1 failed, 5 passed in 0.50s ==========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py . [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py . [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py . [100%]

============================== 1 passed in 0.39s ===============================
```

## Reasons

A plugins' step has no one-digest record: one there is never filed under some family by default. Real path: M3's delta digests readers (scripts/workspaces/migrate_copy.py migration_digests, put_before, record_key) on the records the test builds; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
