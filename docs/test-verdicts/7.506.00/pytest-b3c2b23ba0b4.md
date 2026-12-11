---
item: 7.506.00
test: voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar
digest: 2fac65250fd0886bc599d7794bb9607f1f99bba634602b556ce1628de321b0d0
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

3h, the feedback boards' workspace form, B4b (voc-mp-g's design, ~/reports/voc-mp-g-b4b-design.md; on 7.494.00): a workspace's own erasure by email walks its boards.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar
```

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) In `voc-datalake/lambda/jobs/retention/handler.py`, `return [*phases, *radar_phase, *boards_phase, *projects_phase, *ballots_phase, *raw_phase, *exports_phase,` became `return [*phases, *boards_phase, *radar_phase, *projects_phase, *ballots_phase, *raw_phase, *exports_phase,`. In my scratch tree at train 35's frozen sha (033a5de5f) with the landing fix staged (tree 44e0391e, the staged file copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
index eb1fb4605..a4b7b2061 100644
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1240,7 +1240,7 @@ def _phases(walk: Walk) -> list[str]:
         memory_phase = [PHASE_AGENT_MEMORY] if agent_memory.applies(walk.run, walk.tables, bool(USER_POOL_ID)) else []
         engineering_phase = [PHASE_ENGINEERING_LINEAGE] if (
             engineering_lineage.applies(walk.tables) and engineering_lineage.engineering_job(walk.run)) else []
-        return [*phases, *radar_phase, *boards_phase, *projects_phase, *memory_phase, *ballots_phase, *raw_phase,
+        return [*phases, *boards_phase, *radar_phase, *projects_phase, *memory_phase, *ballots_phase, *raw_phase,
                 *exports_phase, *engineering_phase, *workspace_lineage]
     phases.extend(radar_phase)
     phases.extend(boards_phase)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar ___
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py:190: in test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar
    assert handler._phases(walk) == [handler.PHASE_ITEMS, handler.PHASE_FORM_TESTS, handler.PHASE_RADAR,
E   AssertionError: assert ['items', 'fo...ballots', ...] == ['items', 'fo...ballots', ...]
E     
E     At index 2 diff: 'boards' != 'radar'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar
============================== 1 failed in 0.38s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]

============================== 1 passed in 0.33s ===============================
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
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
