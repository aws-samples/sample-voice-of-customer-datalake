---
item: 7.485.01
test: voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_the_record_names_the_marker_as_soon_as_the_delete_answers_and_keeps_it
digest: 1eb592b3cc4d9efde17cd8ae2808b94734c5259d4762f9f0da6126e18caac4d8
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_the_record_names_the_marker_as_soon_as_the_delete_answers_and_keeps_it
```

## Break

In `voc-datalake/scripts/workspaces/migration_processed_expiry.py`, `record(marked, MARKED)  # the marker named before the check, so a stop after it can still take it off` became `pass  # voc-eval3 break; the marker named before the check, so a stop after it can still take it off`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_processed_expiry.py b/voc-datalake/scripts/workspaces/migration_processed_expiry.py
--- a/voc-datalake/scripts/workspaces/migration_processed_expiry.py
+++ b/voc-datalake/scripts/workspaces/migration_processed_expiry.py
@@ -142,7 +142,7 @@
         return CHANGED
     record(copy, PENDING)  # left pending if the delete raises: it may have gone through (the runner settles it)
     marked = replace(copy, marker=str(s3.delete_object(Bucket=bucket, Key=copy.key).get('VersionId') or ''))
-    record(marked, MARKED)  # the marker named before the check, so a stop after it can still take it off
+    pass  # voc-eval3 break; the marker named before the check, so a stop after it can still take it off
     if _newest_version(s3, bucket, copy.key) != copy.version_id:  # an upload landed since the read: undone
         remove_marker(s3, bucket, ws, copy.key, str(marked.marker))  # the marker alone, so the upload stands
         record(marked, CHANGED)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_the_record_names_the_marker_as_soon_as_the_delete_answers_and_keeps_it __
voc-datalake/lambda/shared/test/test_migration_processed_expiry.py:196: in test_the_record_names_the_marker_as_soon_as_the_delete_answers_and_keeps_it
    assert seen == [('pending', None), ('marked', marker), ('deleted', marker)]
E   AssertionError: assert [('pending', ...05a8b9bd466')] == [('pending', ...05a8b9bd466')]
E     
E     At index 1 diff: ('deleted', '15c8acee-b9d8-4a03-ac7c-f05a8b9bd466') != ('marked', '15c8acee-b9d8-4a03-ac7c-f05a8b9bd466')
E     Right contains one more item: ('deleted', '15c8acee-b9d8-4a03-ac7c-f05a8b9bd466')
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_the_record_names_the_marker_as_soon_as_the_delete_answers_and_keeps_it
========================= 3 failed, 93 passed in 3.45s =========================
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

voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]

============================== 1 passed in 0.58s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]

============================== 1 passed in 0.63s ===============================
```

## Reasons

So a stop after the delete leaves a record that can tell its own marker from any other (the runner's settle). Real path: the expiry's own pieces (scripts/workspaces/migration_processed_expiry.py) and the command's settle (scripts/workspaces/expire_processed.py) over moto's bucket and tables, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha, one per rule (a fix whose tests drive its new store).
