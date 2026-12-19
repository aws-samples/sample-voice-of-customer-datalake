---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_mark_that_cannot_be_written_leaves_the_run_counted
digest: b89284340458334889850eeb1c31319ef81f2f410cd24ee35bd181c4bc2a8ca1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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

3h-M3, the owner's item 1, release (ii): the operator's command that starts 7.611.00's erase_gone_copies, its docs and M3's runbook step.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_mark_that_cannot_be_written_leaves_the_run_counted
```



## Break

A mark's failed put raises (not best effort).

```diff
diff --git a/voc-datalake/lambda/shared/scheduled_runs.py b/voc-datalake/lambda/shared/scheduled_runs.py
--- a/voc-datalake/lambda/shared/scheduled_runs.py
+++ b/voc-datalake/lambda/shared/scheduled_runs.py
@@ -90,7 +90,7 @@
         try:
             self.aggregates.put_item(Item=dict(item))
         except (ClientError, BotoCoreError):
-            logger.exception("The run's waiting mark could not be written", extra={'job': self.item.get('job')})
+            raise  # voc-eval break
 
 
 def run_key(job: str, run_id: str, nonce: str) -> dict[str, str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py F                 [100%]
voc-datalake/lambda/shared/test/test_scheduled_runs.py:332: in test_a_mark_that_cannot_be_written_leaves_the_run_counted
E   AssertionError: assert (ClientError(..._scanner': 1}) == (None, {'memory_scanner': 1})
E     
E     At index 0 diff: ClientError('An error occurred (ProvisionedThroughputExceededException) when calling the PutItem operation: x') != None
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_mark_that_cannot_be_written_leaves_the_run_counted
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `scheduled_runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **Tests the item.** A mark that cannot be written leaves the run counted.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a mark's failed put raises (not best effort)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's 111ed8779 and 8f1c4cb8d at 3be05141f. The break is the one this test was pre-judged on (GO).
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
