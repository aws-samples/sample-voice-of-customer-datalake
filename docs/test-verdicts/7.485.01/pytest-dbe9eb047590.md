---
item: 7.485.01
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_stop_after_the_marker_never_leaves_an_upload_hidden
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_stop_after_the_marker_never_leaves_an_upload_hidden
```

## Break

In `voc-datalake/scripts/workspaces/expire_processed.py`, `states = {f':open{index}': state for index, state in enumerate(expiry.OPEN)}` became `states = {f':open{index}': state for index, state in enumerate(expiry.OPEN[:1])}  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/expire_processed.py b/voc-datalake/scripts/workspaces/expire_processed.py
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -383,7 +383,7 @@
     prefix)."""
     found: list[dict[str, Any]] = []
     start: Mapping[str, Any] | None = None
-    states = {f':open{index}': state for index, state in enumerate(expiry.OPEN)}
+    states = {f':open{index}': state for index, state in enumerate(expiry.OPEN[:1])}  # voc-eval3 break
     while True:
         response = workspaces.query(
             KeyConditionExpression='#pk = :pk AND begins_with(#sk, :sk)',
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__________ test_a_stop_after_the_marker_never_leaves_an_upload_hidden __________
voc-datalake/lambda/shared/test/test_expire_processed.py:618: in test_a_stop_after_the_marker_never_leaves_an_upload_hidden
    assert (report['status'], _settled(report, changed=1), _body(s3, name)) == ('ready', True, b'landed')
E   AssertionError: assert ('ready', False, None) == ('ready', True, b'landed')
E     
E     At index 1 diff: False != True
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_stop_after_the_marker_never_leaves_an_upload_hidden
========================= 1 failed, 95 passed in 3.13s =========================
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

============================== 1 passed in 0.85s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

The walk cannot see the key (its latest entry is the marker, which the listing leaves out); the settle reads its versions, takes the record's own marker off, and the upload stands again: the record ``changed``. Real path: the expiry's own pieces (scripts/workspaces/migration_processed_expiry.py) and the command's settle (scripts/workspaces/expire_processed.py) over moto's bucket and tables, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha, one per rule (a fix whose tests drive its new store).
