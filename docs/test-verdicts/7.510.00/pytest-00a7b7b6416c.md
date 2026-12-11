---
item: 7.510.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_a_one_digest_record_where_the_caller_names_none_is_refused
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_a_one_digest_record_where_the_caller_names_none_is_refused
```

## Break

(Refitted to the code as it is now, the same rule: a one-digest record where the caller names none taken as the design tools'.) In `voc-datalake/scripts/workspaces/migrate_copy.py`, `if single is None:; raise ValueError('a one-digest record in a step that names no family for it'); found.setdefault(single, set()).add(str(row['digest']))` became `found.setdefault(single or DESIGN_TOOLS, set()).add(str(row['digest']))  # voc-eval3 break`. In my scratch tree at train 36's frozen sha (ec9a1890a, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 81c410e7d..1fd38bf9b 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -913,9 +913,7 @@ def _add_one_digest(found: dict[str, set[str]], row: Mapping[str, Any], single:
     """A one-digest record's ``digest`` added under ``single``, the family the caller names; a ``ValueError``
     where it names none (a step with no one-digest record, the plugins')."""
     if row.get('digest'):
-        if single is None:
-            raise ValueError('a one-digest record in a step that names no family for it')
-        found.setdefault(single, set()).add(str(row['digest']))
+        found.setdefault(single or DESIGN_TOOLS, set()).add(str(row['digest']))  # voc-eval3 break
 
 
 #: A delta pass's record (the plugins'; ``_copy_credential``'s, the design tools' and the Radar Exa key's): every whole
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_a_one_digest_record_where_the_caller_names_none_is_refused ________
voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py:31: in test_a_one_digest_record_where_the_caller_names_none_is_refused
    with pytest.raises(ValueError, match="a one-digest record in a step that names no family for it"):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ValueError
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_a_one_digest_record_where_the_caller_names_none_is_refused
============================== 1 failed in 0.45s ===============================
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

============================== 1 passed in 0.42s ===============================
```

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

============================== 1 passed in 0.39s ===============================
```

## Reasons

A plugins' step has no one-digest record: one there is never filed under some family by default. Real path: M3's delta digests readers (scripts/workspaces/migrate_copy.py migration_digests, put_before, record_key) on the records the test builds; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
