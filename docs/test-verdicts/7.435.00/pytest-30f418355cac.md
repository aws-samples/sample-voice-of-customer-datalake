---
item: 7.435.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_radar_reviews
digest: 7bdb242f34684a11d21466e715505a13b4ae1cab902affed1250ce89b5eb097d
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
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

3h-M2, a blocker family's step: the Radar's reviews move into default (the Mac's 19:43; on voc-mp-c's 7.427.00, the radar step, which the lead carries first).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_radar_reviews
```

## Break

In `voc-datalake/lambda/shared/retention.py`, `items = items | (Attr('pk').begins_with(f'{copy.prefix}{_RADAR_PK_PREFIX}')` became `items = items | (Attr('pk').begins_with(f'{copy.prefix}X{_RADAR_PK_PREFIX}')  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
index 3cd256ed3..4bbeae6a6 100644
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -386,7 +386,7 @@ def erase_filter(field: str, value: str, source: str | None, store: str = STORE_
             # M2's radar-reviews copy (scripts/workspaces/migration_radar_reviews.py): the migrating default's Radar
             # reviews are the deployment's, copied, so they go with the deployment's (its marker with each,
             # ``delete_radar_item``; its raw copy, the review's rewritten links).
-            items = items | (Attr('pk').begins_with(f'{copy.prefix}{_RADAR_PK_PREFIX}')
+            items = items | (Attr('pk').begins_with(f'{copy.prefix}X{_RADAR_PK_PREFIX}')  # voc-eval3 break
                              & Attr('pk').contains(_RADAR_ITEMS_MARK) & _radar_review())
     condition = items & match
     return condition & Attr('source_platform').eq(source) if source and field != SOURCE_FIELD else condition
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_radar_reviews _
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:313: in test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_radar_reviews
    assert not {(key['pk'], key['sk']) for key in erased} & left
E   AssertionError: assert not ({('RADAR#rival#ITEMS#2026-01', '2026-01-01#r1'), ('WS#ws_01M9JFJXRGXQMGEAQAPP7X20QB#RADAR#rival#ITEMS#2026-01', '2026-01-01#r1')} & {('RADAR#rival#ITEMS#2026-01', '2026-01-01#r2'), ('RADARID#rival', 'r2'), ('SETTINGS#radar', 'version'), ('WS#ws_01JC3...Y4A5B6C7D8#RADARID#rival', 'r1'), ('WS#ws_01M9JFJXRGXQMGEAQAPP7X20QB#RADAR#rival#ITEMS#2026-01', '2026-01-01#r1'), ...})
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,336+0000","service":"test-voc","workspace_id":"ws_01M9JFJXRGXQMGEAQAPP7X20QB"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_radar_reviews
============================== 1 failed in 0.50s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]

============================== 1 passed in 0.49s ===============================
```

## Reasons

TENETS.md D5: with default migrating, an erasure by author removes the deployment's Radar review and default's copy of it, each with its own marker; another person's review and another workspace's stay. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
