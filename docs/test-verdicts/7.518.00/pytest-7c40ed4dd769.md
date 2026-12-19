---
item: 7.518.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discard_whose_lock_an_erasure_holds_waits_on_the_injected_clock_then_hands_over
digest: 06d73fe5302a541672b1eded17d9f20ed7662710b6ca6ca77826c481cc883360
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discard_whose_lock_an_erasure_holds_waits_on_the_injected_clock_then_hands_over
```

## Break

In `voc-datalake/lambda/jobs/workspace_delete/handler.py`, `lambda: datetime.now(UTC), sleep or time.sleep)` became `lambda: datetime.now(UTC), time.sleep)`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/handler.py b/voc-datalake/lambda/jobs/workspace_delete/handler.py
--- a/voc-datalake/lambda/jobs/workspace_delete/handler.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/handler.py
@@ -294,7 +294,7 @@
         # M4's discard holds the migration lock page by page (discard_lock.py); any other delete holds nothing. The
         # lock's row is voc-aggregates' own: the settings readers' handle above.
         self.discard = discard_lock.for_job(row, self.ctx.settings, lambda: has_time_left(context, TIME_RESERVE_MS),
-                                            lambda: datetime.now(UTC), sleep or time.sleep)
+                                            lambda: datetime.now(UTC), time.sleep)
         self._take_phase_from_the_row()
 
     def _take_phase_from_the_row(self) -> None:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py F         [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:255: in test_a_discard_whose_lock_an_erasure_holds_waits_on_the_injected_clock_then_hands_over
voc-datalake/lambda/jobs/workspace_delete/handler.py:679: in handle_event
voc-datalake/lambda/jobs/workspace_delete/handler.py:321: in execute
voc-datalake/lambda/jobs/workspace_delete/handler.py:341: in _execute
voc-datalake/lambda/jobs/workspace_delete/handler.py:386: in _sweeps
voc-datalake/lambda/jobs/workspace_delete/handler.py:395: in _sweep
voc-datalake/lambda/jobs/workspace_delete/discard_lock.py:62: in before_page
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:157: in real_clock
E   AssertionError: a wait on the real clock: the job must sleep on the clock it is given
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discard_whose_lock_an_erasure_holds_waits_on_the_injected_clock_then_hands_over
========================= 1 failed, 1 warning in 1.05s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 1.07s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 1.09s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 1.07s =========================
```

## Reasons

`test_a_discard_whose_lock_an_erasure_holds_waits_on_the_injected_clock_then_hands_over`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
