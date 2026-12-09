---
item: 7.506.00
test: voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar
digest: b14c281aad92088ebfa13a5a54df01bd5a17281edee2fbb8fdd9af1a4ef98e7c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B4b (voc-mp-g's design, ~/reports/voc-mp-g-b4b-design.md; on 7.494.00): a workspace's own erasure by email walks its boards.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `return [*phases, *radar_phase, *boards_phase, *projects_phase, *ballots_phase, *raw_phase, *exports_phase,` became `return [*phases, *boards_phase, *radar_phase, *projects_phase, *ballots_phase, *raw_phase, *exports_phase,`. In my scratch tree at train 35's frozen sha (033a5de5f) with the landing fix staged (tree 44e0391e, the staged file copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1228,7 +1228,7 @@
     if walk.run.get('workspace_id'):
         # Default's own whole-source job (7.475.00) sweeps its own folders of the source after its items.
         raw_phase = [PHASE_RAW] if walk.run.get('field') == SOURCE_FIELD else []
-        return [*phases, *radar_phase, *boards_phase, *projects_phase, *ballots_phase, *raw_phase, *exports_phase,
+        return [*phases, *boards_phase, *radar_phase, *projects_phase, *ballots_phase, *raw_phase, *exports_phase,
                 *workspace_lineage]
     phases.extend(radar_phase)
     phases.extend(boards_phase)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__ test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar ___
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py:169: in test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar
    assert handler._phases(walk) == [handler.PHASE_ITEMS, handler.PHASE_FORM_TESTS, handler.PHASE_RADAR,
E   AssertionError: assert ['items', 'fo...ballots', ...] == ['items', 'fo...ballots', ...]
E     
E     At index 2 diff: 'boards' != 'radar'
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar
========================= 1 failed, 5 passed in 1.41s ==========================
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

voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]

============================== 1 passed in 0.34s ===============================
```

## Reasons

A job that names a workspace: its items, form tests, Radar, then its boards (7.506.00), then its people phases, ballots, exports and lineage marks; the boards only for an erasure by email (no other source). Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
