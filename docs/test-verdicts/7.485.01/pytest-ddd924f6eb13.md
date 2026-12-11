---
item: 7.485.01
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_record_once_unresolved_is_stamped_once_and_keeps_its_stamp_when_settled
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_record_once_unresolved_is_stamped_once_and_keeps_its_stamp_when_settled
```

## Break

In `voc-datalake/scripts/workspaces/expire_processed.py`, `if state == expiry.UNRESOLVED and 'unresolved_at' not in row:` became `if state == expiry.UNRESOLVED:  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/expire_processed.py b/voc-datalake/scripts/workspaces/expire_processed.py
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -355,7 +355,7 @@
     holder, release, max_pages = run
     state, take_off = _judged_open(store, ws, row, name, max_pages)
     if state in (expiry.STILL_CURRENT, expiry.UNRESOLVED):
-        if state == expiry.UNRESOLVED and 'unresolved_at' not in row:
+        if state == expiry.UNRESOLVED:  # voc-eval3 break
             store.settle({**row, 'unresolved_at': now().isoformat()}, row)
         return state
     if take_off and name is not None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_record_once_unresolved_is_stamped_once_and_keeps_its_stamp_when_settled _
voc-datalake/lambda/shared/test/test_expire_processed.py:382: in test_a_record_once_unresolved_is_stamped_once_and_keeps_its_stamp_when_settled
    assert [(row['state'], row['unresolved_at']) for row in world.settled] == [
E   AssertionError: assert [('pending', ...00:00+00:00')] == [('not_curren...00:00+00:00')]
E     
E     At index 0 diff: ('pending', '2026-12-08T12:00:00+00:00') != ('not_current', '2026-12-08T09:00:00+00:00')
E     Left contains one more item: ('not_current', '2026-12-08T09:00:00+00:00')
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_record_once_unresolved_is_stamped_once_and_keeps_its_stamp_when_settled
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

## Reasons

So a later not_current (its hidden upload aged out, or put back by hand) still says it was unresolved. Real path: the expiry's own pieces (scripts/workspaces/migration_processed_expiry.py) and the command's settle (scripts/workspaces/expire_processed.py) over moto's bucket and tables, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha, one per rule (a fix whose tests drive its new store).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
