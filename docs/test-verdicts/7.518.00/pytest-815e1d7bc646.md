---
item: 7.518.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discard_that_fails_lets_go_of_the_lock
digest: 0a5ac6e551bdbb675f72a54690b15caccb4813f07f23e5041d58ff15db5f1f88
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discard_that_fails_lets_go_of_the_lock
```

## Break

In `voc-datalake/lambda/jobs/workspace_delete/handler.py`, `self._end_discard()` became `pass  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/handler.py b/voc-datalake/lambda/jobs/workspace_delete/handler.py
--- a/voc-datalake/lambda/jobs/workspace_delete/handler.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/handler.py
@@ -503,7 +503,7 @@
     def fail(self, error: str) -> dict[str, Any]:
         """End the job ``failed`` with ``error`` (no row content), its checkpoint kept for a resume; a discard lets
         go of the migration lock (a resume takes it again at its first page)."""
-        self._end_discard()
+        pass  # voc-eval3 break
         written = workspace_deletes.finish_job(self.workspaces, self.scope.ws, self.run.generation,
                                                workspace_deletes.FAILED,
                                                {'error': error, 'progress_at': now_iso(),
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py F         [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:231: in test_a_discard_that_fails_lets_go_of_the_lock
E   AssertionError: assert 'migration-discard-ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#c0ffee' is None
E    +  where 'migration-discard-ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#c0ffee' = <function holder at 0xfbbf02ba2b90>(dynamodb.Table(name='test-aggregates'), datetime.datetime(2026, 12, 10, 12, 0, 0, 945878, tzinfo=datetime.timezone.utc))
E    +    where <function holder at 0xfbbf02ba2b90> = migration_lock.holder
E    +    and   dynamodb.Table(name='test-aggregates') = World(feedback=dynamodb.Table(name='test-feedback'), aggregates=dynamodb.Table(name='test-aggregates'), memory=dynamod...versations'), agents=dynamodb.Table(name='test-agents'), feature_requests=dynamodb.Table(name='test-feature-requests')).aggregates
E    +    and   datetime.datetime(2026, 12, 10, 12, 0, 0, 945878, tzinfo=datetime.timezone.utc) = _now()
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discard_that_fails_lets_go_of_the_lock
========================= 1 failed, 1 warning in 1.06s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_discard_that_fails_lets_go_of_the_lock`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
