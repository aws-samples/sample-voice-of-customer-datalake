---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_waiting_rows_end_is_an_end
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_waiting_rows_end_is_an_end
```



## Break

The end's put carries a waiting mark (an ended row still reads waiting).

```diff
diff --git a/voc-datalake/lambda/shared/scheduled_runs.py b/voc-datalake/lambda/shared/scheduled_runs.py
--- a/voc-datalake/lambda/shared/scheduled_runs.py
+++ b/voc-datalake/lambda/shared/scheduled_runs.py
@@ -117,7 +117,7 @@
     finally:
         ended = clock()
         try:
-            aggregates.put_item(Item={**row, 'ended_at': ended.isoformat(),
+            aggregates.put_item(Item={**row, WAITING: ended.isoformat(), 'ended_at': ended.isoformat(),  # voc-eval break
                                       'ttl': int(ended.timestamp()) + ENDED_TTL_SECONDS})
         except (ClientError, BotoCoreError):
             logger.exception("The run's end could not be recorded; it counts until its end time",
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py F                 [100%]
voc-datalake/lambda/shared/test/test_scheduled_runs.py:305: in test_a_waiting_rows_end_is_an_end
E   assert [(True, True)] == [(True, False)]
E     
E     At index 0 diff: (True, True) != (True, False)
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_waiting_rows_end_is_an_end
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `scheduled_runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

## Reasons

- **Tests the item.** A waiting rows end is an end.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the end's put carries a waiting mark (an ended row still reads waiting)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's 111ed8779 and 8f1c4cb8d at 3be05141f. Not covered at the pre-judge; this break is new at the record, red at the test's own assertion.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
