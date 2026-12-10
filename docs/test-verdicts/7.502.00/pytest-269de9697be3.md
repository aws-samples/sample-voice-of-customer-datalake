---
item: 7.502.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
digest: 9e783d941e6800d25637bd40007517d2368ee9e494202ef36863bb2751834691
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: ecf475a6b9eed8a5a65f6e4417f2c42d4dfe362c
tree: 4bba21eed95d3a62f8bb4655ec2d07238d9102fa
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3: M3's delta deletes an ask's copies its sender or an administrator deleted since M2 (voc-lead's 23:48, agreed with voc-mp-b at 02:31).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
```

## Break

(Refitted to the code as it is now, the same rule: gone_verdict's unplaced test now also skips the pins' and chunks' markers (7.523.00, 7.524.00); the break still leaves participants out of it.) In `voc-datalake/scripts/workspaces/migrate_copy.py`, `if not family.endswith(NO_TTL) and (family in GONE_UNPLACED or family not in GONE_POLICY)}` became `if not family.endswith(NO_TTL) and family != 'participants'  # voc-eval3 break; and (family in GONE_UNPLACED or family not in GONE_POLICY)}`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 3d66a151f..6749962a3 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3422,7 +3422,7 @@ def gone_verdict(gone: Mapping[str, int]) -> dict[str, Any]:
     counts every family found, by family, no key, so one walk under the freeze shows them all."""
     # Unplaced on purpose (GONE_UNPLACED) or by none: a family a copy step gained since, not in either list.
     unplaced = {family: count for family, count in gone.items()
-                if not family.endswith((NO_TTL, PINS_KEPT, CHUNKS_KEPT))
+                if not family.endswith((NO_TTL, PINS_KEPT, CHUNKS_KEPT)) and family != 'participants'  # voc-eval3 break
                 and (family in GONE_UNPLACED or family not in GONE_POLICY)}
     kept = {family: count for family, count in gone.items()
             if GONE_POLICY.get(family) == GONE_STOP or family.endswith(NO_TTL)}
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_an_erasure_by_email_still_stops_m3_on_the_persons_partition _______
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:277: in test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
    assert (report['status'], report.get('reason')) == ('refused', 'delta_gone_unplaced')
E   AssertionError: assert ('ready', None) == ('refused', '...one_unplaced')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-10 12:00:00,622+0000","service":"test-shared","workspace_id":"ws_01M9FX673BBJ8PRVN401HCDTC8"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
============================== 1 failed in 0.99s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.90s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.87s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.84s ===============================
```

## Reasons

The erasure (shared/participants_erasure.py) strips each recipient row, kept, and deletes the person's whole partition, their META with their mirrors: the META is the ``participants`` family's, still unplaced, so M3 refuses by name and deletes nothing, the asks' copies kept. Real path: M3's delta-gone step and M2's participant-asks step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38 changed the code around the Break (B5's STEPPED entry, 7.522.00's import-processed delta, 7.523.00 and 7.524.00's GONE_APPLIED and gone_verdict); the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
