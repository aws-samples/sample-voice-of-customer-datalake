---
item: 7.485.01
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_marker_the_record_does_not_name_is_left_with_the_record_open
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_marker_the_record_does_not_name_is_left_with_the_record_open
```

## Break

(Refitted to the code as it is now, the same rule: a run that left a record unresolved (a marker the record does not name) is reported done (ready, expired), never refused settle_unresolved.) In `voc-datalake/scripts/workspaces/expire_processed.py`, `if stopped is None and unresolved:` became `if False:  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/expire_processed.py b/voc-datalake/scripts/workspaces/expire_processed.py
index 7bd0fb43c..492bb1b38 100644
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -342,7 +342,7 @@ def _settle_open(store: Store, ws: str, key: bytes, tally: _Tally, run: tuple[st
 
     stopped = _held(store.lock, holder, work, lock, stop)
     if stopped is None and unresolved:
-        return stop(m1.REFUSED, reason=SETTLE_UNRESOLVED, unresolved_records=unresolved)
+        return stop(m1.READY, outcome=EXPIRED, reason=SETTLE_UNRESOLVED, unresolved_records=unresolved)  # voc-eval3 break
     return stopped
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_a_marker_the_record_does_not_name_is_left_with_the_record_open ______
voc-datalake/lambda/shared/test/test_expire_processed.py:632: in test_a_marker_the_record_does_not_name_is_left_with_the_record_open
    assert (report['status'], report['reason'], _settled(report, unresolved=1), _body(s3, name)) == (
E   AssertionError: assert ('ready', 'se...', True, None) == ('refused', '...', True, None)
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,546+0000","service":"test-shared","workspace_id":"ws_01M9JFJY0Y42HHE10EX74FPPS8"}
------------------------------ Captured log call -------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_marker_the_record_does_not_name_is_left_with_the_record_open
============================== 1 failed in 0.82s ===============================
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

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]

============================== 1 passed in 0.81s ===============================
```

## Reasons

A stop before the record named its marker: whose marker hides the upload cannot be told, so nothing is guessed: the marker stays, the record stays ``pending``, and the run refuses ``settle_unresolved`` naming it. Real path: the expiry's own pieces (scripts/workspaces/migration_processed_expiry.py) and the command's settle (scripts/workspaces/expire_processed.py) over moto's bucket and tables, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha, one per rule (a fix whose tests drive its new store).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
