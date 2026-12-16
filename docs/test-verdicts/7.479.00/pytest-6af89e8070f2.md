---
item: 7.479.00
test: voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark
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

Default's own whole-source erasure (7.475.00), its two follow-ups from train 30's carry: a job refused inside M3's cut-over fails with a name of its own and says what to do, and default's lock is pin…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `raise CutOverUnderway` became `raise ValueError('A whole-source erasure names default alone, once it is active')  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -606,7 +606,7 @@
         # Past the holder's check ``migrating_default`` answers default only with the mark AND the freeze row, so the
         # freeze row alone decides the cut-over (platform_workspaces.py).
         if deployment_frozen(listing):
-            raise CutOverUnderway
+            raise ValueError('A whole-source erasure names default alone, once it is active')  # voc-eval3 break
         return scope
     if field not in WORKSPACE_ERASE_FIELDS:
         raise ValueError('This erasure cannot name a workspace')
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:143: in test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:166: in _refused_inside_the_cut_over
E   AssertionError: assert 'the deployment is moving into the default workspace: start the whole-source erasure again once the cut-over has ended and writes are open' in 'Run failed (ValueError)'
E    +  where 'the deployment is moving into the default workspace: start the whole-source erasure again once the cut-over has ended and writes are open' = <class 'jobs.retention.handler.CutOverUnderway'>.what_to_do
E    +    where <class 'jobs.retention.handler.CutOverUnderway'> = handler.CutOverUnderway
FAILED voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

Default active, no mark, the freeze row there: the worker refuses it, as every state with the freeze row standing (the route leaves the cut-over to this check). Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over 2565b54ca (voc-eval3's 22:5x (12-08) line in voc-lead.md), its breaks run again here; judged as a fix: red with the fix reverted.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.479.00, taken for voc-eval3/1 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94f71b76 at 8df117e84 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
