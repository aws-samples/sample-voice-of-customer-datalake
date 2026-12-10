---
item: 7.490.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_finished_pass_rerun_that_puts_and_then_fails_its_record_keeps_both_puts_known
digest: ef2bbab90940ba74442f183f189c75127add15609e3f2823949dfd20d918de5c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 90e5b3a68d8607c3c9e5b20ec0a9b52c3b424b4e
tree: 054bc08940babfcf88ac8e2c3c2bfb9d2764de35
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3: a rerun of a delta pass keeps what its earlier attempts recorded putting.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_finished_pass_rerun_that_puts_and_then_fails_its_record_keeps_both_puts_known
```

## Break

(Refitted to the code as it is now, the same rule: an earlier attempt's puts forgotten: put_before names none.) 7.490.00's fix reverted: its change to `voc-datalake/scripts/workspaces/migrate_copy.py` (commit bb5bbf586) applied in reverse, every hunk, so a rerun of a delta pass records only its own attempt's puts again. In my scratch tree at train 33's frozen sha (418943abe) with the landing fix staged (tree 1dfa6384, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index d030c00ba..25027cb40 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -928,6 +928,7 @@ PUT_BEFORE: Final = 'put_before'
 
 
 def put_before(row: Mapping[str, Any], *, single: str | None) -> dict[str, list[str]]:
+    return {}  # voc-eval3 break
     """Every whole digest this pass's record ``row`` (as read before its new write) names, by family
     (``PUT_BEFORE``): its ``targets``, its ``digests`` (the plugins' done record) and its earlier ``put_before``; a
     credential's one-digest ``digest`` is ``single``'s, the credential's family, which every call names (None for the
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_finished_pass_rerun_that_puts_and_then_fails_its_record_keeps_both_puts_known _
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py:575: in test_a_finished_pass_rerun_that_puts_and_then_fails_its_record_keeps_both_puts_known
    _digest(script, tokens_copied, second)} <= set(row['put_before']['design-tools'])
                                                   ^^^^^^^^^^^^^^^^^
E   KeyError: 'put_before'
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-10 12:00:00,647+0000","service":"test-shared","workspace_id":"ws_01M9FX6743MTNSCFKWDFRY8FN5"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_finished_pass_rerun_that_puts_and_then_fails_its_record_keeps_both_puts_known
============================== 1 failed in 1.36s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.23s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.25s ===============================
```

## Reasons

A done (its record's ``digest``); the same freeze's rerun puts B and fails its done record; then a third attempt for C fails its put: default holds B, named by the second's targets carried into the third's ``put_before``, beside A from the done record's ``digest``. Real path: M3's delta pass (scripts/workspaces/migrate_copy.py's plugins, design-tools and radar-exa steps) over moto's tables and secrets through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as a fix: red with the fix reverted (its own change, every hunk); its breaks written here.
- **Re-recorded** by voc-eval3/1: Moved at train 42's freeze (90e5b3a68): 7.542.00 (the mirror) rewrote the code around the Break; the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
