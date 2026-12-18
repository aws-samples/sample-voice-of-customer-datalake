---
item: 7.506.00
test: voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar
digest: 711dac1cbc750c7156e5deec1566cc1a294cd223190b68222a5b45bfdcc1fcf7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1322,7 +1322,7 @@
         memory_phase = [PHASE_AGENT_MEMORY] if agent_memory.applies(walk.run, walk.tables, bool(USER_POOL_ID)) else []
         engineering_phase = [PHASE_ENGINEERING_LINEAGE] if (
             engineering_lineage.applies(walk.tables) and engineering_lineage.engineering_job(walk.run)) else []
-        return [*phases, *radar_phase, *boards_phase, *projects_phase, *memory_phase, *ballots_phase, *raw_phase,
+        return [*phases, *boards_phase, *radar_phase, *projects_phase, *memory_phase, *ballots_phase, *raw_phase,
                 *exports_phase, *workspace_lineage, *engineering_phase]
     phases.extend(radar_phase)
     phases.extend(boards_phase)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py:190: in test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar
E   AssertionError: assert ['items', 'fo...ballots', ...] == ['items', 'fo...ballots', ...]
E     
E     At index 2 diff: 'boards' != 'radar'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

A job that names a workspace: its items, form tests, Radar, then its boards (7.506.00), then its people phases, ballots, exports and lineage marks; the boards only for an erasure by email (no other source). Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19), for its own evaluator, voc-eval3: train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
