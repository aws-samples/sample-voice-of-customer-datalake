---
item: 7.485.01
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_record_whose_delete_never_took_is_left_open_and_the_run_is_done
digest: 734b0790de37dc05c64982aef4cdaaf28a46aac466097110b1b8bf0f8c15474e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: 5f4804ab825faa83421cbbd97a6b4482f40a01e1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_record_whose_delete_never_took_is_left_open_and_the_run_is_done
```

## Break

In `voc-datalake/scripts/workspaces/expire_processed.py`, `if state in (expiry.STILL_CURRENT, expiry.UNRESOLVED):` became `if state == expiry.UNRESOLVED:  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/expire_processed.py b/voc-datalake/scripts/workspaces/expire_processed.py
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -354,7 +354,7 @@
     record changed since it was read)."""
     holder, release, max_pages = run
     state, take_off = _judged_open(store, ws, row, name, max_pages)
-    if state in (expiry.STILL_CURRENT, expiry.UNRESOLVED):
+    if state == expiry.UNRESOLVED:  # voc-eval3 break
         if state == expiry.UNRESOLVED and 'unresolved_at' not in row:
             store.settle({**row, 'unresolved_at': now().isoformat()}, row)
         return state
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____ test_a_record_whose_delete_never_took_is_left_open_and_the_run_is_done ____
voc-datalake/lambda/shared/test/test_expire_processed.py:399: in test_a_record_whose_delete_never_took_is_left_open_and_the_run_is_done
    assert (report['status'], _settled(report, still_current=1), world.settled) == ('ready', True, [])
E   AssertionError: assert ('ready', Tru...: 'v9', ...}]) == ('ready', True, [])
E     
E     At index 2 diff: [{'pk': 'WS#ws_01M98602E47SBH5HYT2TQGZP8M', 'sk': 'MIGRATION#expired#processed#x#v9', 'state': 'still_current', 'version_id': 'v9', 'holder': 'migration-m4-abc123', 'release': '7.0', 'at': '2026-12-08T12:00:00+00:00', 'settle_reason': 'open_after_a_stop', 'settled_from': 'pending', 'delete_holder': 'migration-m4-old', 'delete_release': '6.9', 'delete_at': '2026-12-07T09:00:00+00:00'}] != []
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_record_whose_delete_never_took_is_left_open_and_the_run_is_done
========================= 1 failed, 95 passed in 3.56s =========================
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

voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]

============================== 1 passed in 0.38s ===============================
```

## Reasons

`test_a_record_whose_delete_never_took_is_left_open_and_the_run_is_done`: as its name says. Real path: the expiry's own pieces (scripts/workspaces/migration_processed_expiry.py) and the command's settle (scripts/workspaces/expire_processed.py) over moto's bucket and tables, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha, one per rule (a fix whose tests drive its new store).
