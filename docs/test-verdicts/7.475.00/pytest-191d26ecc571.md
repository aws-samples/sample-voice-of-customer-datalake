---
item: 7.475.00
test: voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_job_erases_its_items_of_the_source_and_its_own_folders_only
digest: 9808fe5ddca1f0dbca19e08641290690b866ec504cf41c25948715ee277ef7c0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/lambda/jobs/retention/handler.py`, `raw_phase = [PHASE_RAW] if walk.run.get('field') == SOURCE_FIELD else []` became `raw_phase = []  # voc-eval3 break`. In my scratch tree at train 30's frozen sha (5a86bab0d) with the landing fix staged (tree ad970e4a, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1280,7 +1280,7 @@
     boards_phase = [PHASE_BOARDS] if boards.STORE_BOARDS in walk.tables and boards.applies(walk.run) else []
     if walk.run.get('workspace_id'):
         # Default's own whole-source job (7.475.00) sweeps its own folders of the source after its items.
-        raw_phase = [PHASE_RAW] if walk.run.get('field') == SOURCE_FIELD else []
+        raw_phase = []  # voc-eval3 break
         # 3g3-c part 4: the engineering scope's own workspace's erasure (default's, once ENGINEERING_WORKSPACE names
         # it) also walks the agents' memory and the engineering marks, in the deployment's order; never another's.
         memory_phase = [PHASE_AGENT_MEMORY] if agent_memory.applies(walk.run, walk.tables, bool(USER_POOL_ID)) else []
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:92: in test_defaults_job_erases_its_items_of_the_source_and_its_own_folders_only
E   AssertionError: assert ['ws/ws_01JC3.../orphan.json'] == []
E     
E     Left contains one more item: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/web_trustpilot_example_air/2025/12/31/orphan.json'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_job_erases_its_items_of_the_source_and_its_own_folders_only
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_defaults_job_erases_its_items_of_the_source_and_its_own_folders_only`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.475.00, taken for voc-eval3/1 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94f71b76 at 8df117e84 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
