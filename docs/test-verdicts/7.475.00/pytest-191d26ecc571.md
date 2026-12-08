---
item: 7.475.00
test: voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_job_erases_its_items_of_the_source_and_its_own_folders_only
digest: 231b8450e4647f26a1677793361cf82b2c0c7af55ccc3dcb0fbc0245364e3aac
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 5a86bab0ddc4cfd09c32b5a281c021b9e210b09d
tree: ad970e4a9c0aa941b0adb3156d5503f27019bde1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Default's own whole-source erasure: a route past the move for erasing one of default's sources.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_job_erases_its_items_of_the_source_and_its_own_folders_only
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `raw_phase = [PHASE_RAW] if walk.run.get('field') == SOURCE_FIELD else []` became `raw_phase = []  # voc-eval3 break`. In my scratch tree at train 30's frozen sha (5a86bab0d) with the landing fix staged (tree ad970e4a, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1179,7 +1179,7 @@
     radar_phase = [PHASE_RADAR] if STORE_RADAR in walk.tables else []
     if walk.run.get('workspace_id'):
         # Default's own whole-source job (7.475.00) sweeps its own folders of the source after its items.
-        raw_phase = [PHASE_RAW] if walk.run.get('field') == SOURCE_FIELD else []
+        raw_phase = []  # voc-eval3 break
         return [*phases, *radar_phase, *projects_phase, *ballots_phase, *raw_phase, *exports_phase,
                 *workspace_lineage]
     phases.extend(radar_phase)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__ test_defaults_job_erases_its_items_of_the_source_and_its_own_folders_only ___
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:92: in test_defaults_job_erases_its_items_of_the_source_and_its_own_folders_only
    assert _versions(aws, f'ws/{DEFAULT}/raw/{SOURCE}/') == []
E   AssertionError: assert ['ws/ws_01JC3.../orphan.json'] == []
E     
E     Left contains one more item: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/web_trustpilot_example_air/2025/12/31/orphan.json'
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_job_erases_its_items_of_the_source_and_its_own_folders_only
========================= 1 failed, 12 passed in 2.59s =========================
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

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.57s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.96s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.57s ===============================
```

## Reasons

`test_defaults_job_erases_its_items_of_the_source_and_its_own_folders_only`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
