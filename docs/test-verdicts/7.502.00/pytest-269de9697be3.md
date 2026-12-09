---
item: 7.502.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
digest: 1cca9b7e2f1e64bbf2ee6e12c2697d2005bb479d4afdba85cdbf41a4842cb9a2
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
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

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `if not family.endswith(NO_TTL) and (family in GONE_UNPLACED or family not in GONE_POLICY)}` became `if not family.endswith(NO_TTL) and family != 'participants'  # voc-eval3 break; and (family in GONE_UNPLACED or family not in GONE_POLICY)}`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3155,7 +3155,8 @@
     family found, by family, no key, so one walk under the freeze shows them all."""
     # Unplaced on purpose (GONE_UNPLACED) or by none: a family a copy step gained since, not in either list.
     unplaced = {family: count for family, count in gone.items()
-                if not family.endswith(NO_TTL) and (family in GONE_UNPLACED or family not in GONE_POLICY)}
+                if not family.endswith(NO_TTL) and family != 'participants'  # voc-eval3 break
+                and (family in GONE_UNPLACED or family not in GONE_POLICY)}
     kept = {family: count for family, count in gone.items()
             if GONE_POLICY.get(family) == GONE_STOP or family.endswith(NO_TTL)}
     not_built = {family: count for family, count in gone.items()
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______ test_an_erasure_by_email_still_stops_m3_on_the_persons_partition _______
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:277: in test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
    assert (report['status'], report.get('reason')) == ('refused', 'delta_gone_unplaced')
E   AssertionError: assert ('ready', None) == ('refused', '...one_unplaced')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
========================= 1 failed, 12 passed in 3.87s =========================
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

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.83s ===============================
```

## Reasons

The erasure (shared/participants_erasure.py) strips each recipient row, kept, and deletes the person's whole partition, their META with their mirrors: the META is the ``participants`` family's, still unplaced, so M3 refuses by name and deletes nothing, the asks' copies kept. Real path: M3's delta-gone step and M2's participant-asks step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
