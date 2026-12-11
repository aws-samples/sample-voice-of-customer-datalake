---
item: 7.485.01
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_the_records_are_read_again_under_the_hold_and_one_opened_since_the_listing_is_left
digest: 609bca22d3dd6b18db80ba7f1433fe84f75b885f07cb038a1d6ec1d3c40b55f1
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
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

Option C part 2's settle, as the carry's review of 7.478.00 asked (voc-lead's 23:03): a delete's record names its marker, so a later run can take it off an upload it hid; a record a stop left open is…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_expire_processed.py::test_the_records_are_read_again_under_the_hold_and_one_opened_since_the_listing_is_left
```

## Break

In `voc-datalake/scripts/workspaces/expire_processed.py`, `for row in store.open_records(ws):` became `for row in first:  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/expire_processed.py b/voc-datalake/scripts/workspaces/expire_processed.py
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -331,7 +331,7 @@
     unresolved: list[dict[str, str | None]] = []
 
     def work() -> None:
-        for row in store.open_records(ws):
+        for row in first:  # voc-eval3 break
             if record_digest(row) not in asked:  # opened since the keys were listed: the next run's
                 continue
             state = _settle_one(store, ws, row, names.get(record_digest(row)), run, now)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_the_records_are_read_again_under_the_hold_and_one_opened_since_the_listing_is_left _
voc-datalake/lambda/shared/test/test_expire_processed.py:422: in test_the_records_are_read_again_under_the_hold_and_one_opened_since_the_listing_is_left
    assert ('remove_marker', 'ws/k', 'm9') in world.events
E   AssertionError: assert ('remove_marker', 'ws/k', 'm9') in [('take', 'migration-m4-abc123'), ('record', 'pending', 'MIGRATION#expired#processed#d8bd15372a43b4c5ffe1729bec4ed64cc...4ed64cc9d79f680f68fcda40950b9e599f7906#v-a'), ('release', 'migration-m4-abc123'), ('take', 'migration-m4-abc123'), ...]
E    +  where [('take', 'migration-m4-abc123'), ('record', 'pending', 'MIGRATION#expired#processed#d8bd15372a43b4c5ffe1729bec4ed64cc...4ed64cc9d79f680f68fcda40950b9e599f7906#v-a'), ('release', 'migration-m4-abc123'), ('take', 'migration-m4-abc123'), ...] = <shared.test.test_expire_processed.World object at 0xf67c5a36f0e0>.events
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_expire_processed.py::test_the_records_are_read_again_under_the_hold_and_one_opened_since_the_listing_is_left
============================== 1 failed in 0.46s ===============================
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

voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]

============================== 1 passed in 0.41s ===============================
```

## Reasons

A record named its marker since the first read is judged as it is now; one opened since is the next run's. Real path: the expiry's own pieces (scripts/workspaces/migration_processed_expiry.py) and the command's settle (scripts/workspaces/expire_processed.py) over moto's bucket and tables, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha, one per rule (a fix whose tests drive its new store).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
