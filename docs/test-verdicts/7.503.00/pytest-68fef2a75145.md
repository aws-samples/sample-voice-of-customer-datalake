---
item: 7.503.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating
digest: 9ee2f727a495edb2b6e8160d5953572684d06b2bd67e9ba3d9974b6b62899bcd
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2/M3: each page of a walk reads default's META again under its hold (voc-eval2's 03:15 observation on 7.501.00).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `except DefaultNotMigrating:  # opened or deleted since the last page` became `except NotFoundError:  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2635,7 +2635,7 @@
                 _copy_one_page, store, step, ws, key, families, cursor, pages + 1, now, guard, holder, inline), lock)
         except PageLockHeld as yielded:  # an erasure waits or holds the lock: a rerun resumes from the checkpoint
             return stopped_at(reason=yielded.reason, **shown_inline())
-        except DefaultNotMigrating:  # opened or deleted since the last page
+        except NotFoundError:  # voc-eval3 break
             return stopped_at(reason=DEFAULT_NOT_MIGRATING, **shown_inline())
         except _PAGE_STOPS as stopped:  # each named (``_stopped_fields``); a rerun redoes the page
             return stopped_at(**_stopped_fields(stopped), **shown_inline())
```

## Red

```
_____ test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py:106: in test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating
    with pytest.raises(NotFoundError) as raised:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE NotFoundError
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating
============================== 1 failed in 0.93s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 1.28s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

## Reasons

`test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating`: as its name says. Real path: M2's and M3's walks (scripts/workspaces/migrate_copy.py, rows, objects and delta-gone) over moto's tables and bucket; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as plumbing: each test red on an isolating break of the per-page check it holds; written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree ce31f891 at b00a9ee68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 39 (at b00a9ee68) as 7.503.00, taken for voc-eval3/1 (voc-lead's 05:14 split: the delta-world moves of f949d4a93): a later carry edited this test's file or its chain, which moved its digest.
