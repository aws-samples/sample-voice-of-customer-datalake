---
item: 7.234.00
test: voc-datalake/lambda/api/test/test_integrations_handler_mutation.py::TestRunningASource::test_no_aggregates_table_is_a_500_and_nothing_runs
digest: de82d9218b16ec370a7781fc9777516d26e98610b7282babefffcbd824a7053d
verdict: ACCEPT
evaluator: voc-eval/156
author: voc-mp-e/author
sha: 5e5041841
tree: 63a6030d542aa472548ddee1f062d7fd1d9c4848
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A connector run is said to have started only once its run record is written: `POST /sources/{source}/run` writes the `SOURCE_RUN#` row first and, when it cannot (no aggregates table, or the write fails), answers a 500 saying the run was not started and invokes nothing; the approval card reads the run's row back where it was started and says "Started" only when it is there.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_integrations_handler_mutation.py::TestRunningASource::test_no_aggregates_table_is_a_500_and_nothing_runs
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f89cd5cd8, the carry's base.

## Break

With no aggregates table the route answers that the run was triggered, with no row written.

```diff
diff --git a/voc-datalake/lambda/api/integrations_handler.py b/voc-datalake/lambda/api/integrations_handler.py
--- a/voc-datalake/lambda/api/integrations_handler.py
+++ b/voc-datalake/lambda/api/integrations_handler.py
@@ -1069,7 +1069,7 @@
     table = _aggregates()
     if not table:
         logger.error("No aggregates table: the run could not be recorded", extra={"source": source})
-        raise ServiceError(_run_not_recorded(source))
+        return {"success": True, "message": f"Triggered {source} ingestor", "source": source, "execution_id": execution_id}
     try:
         table_view(scope, table).put_item({
             'pk': source_run_partition(scope, source), 'sk': execution_id,
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_integrations_handler_mutation.py F     [100%]
voc-datalake/lambda/api/test/test_integrations_handler_mutation.py:572: in test_no_aggregates_table_is_a_500_and_nothing_runs
E   AssertionError: assert (200, {'succe...00_c3cd6772'}) == (500, {'succe... Try again.'})
E     
E     At index 0 diff: 200 != 500
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_integrations_handler_mutation.py::TestRunningASource::test_no_aggregates_table_is_a_500_and_nothing_runs
========================= 1 failed, 1 warning in 0.78s =========================
```

## Green

After `integrations_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_integrations_handler_mutation.py .     [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_integrations_handler_mutation.py .     [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_integrations_handler_mutation.py .     [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** No aggregates table is a 500 and nothing runs.
- **Real path.** The real route (`integrations_handler`'s app resolving `POST /sources/{source}/run`), with the aggregates table, the Lambda client and the logger stubbed or, in the workspace case, the moto world of the operator-route suite; nothing of the route's own logic mocked.
- **Not a tautology.** The expected status, body and calls are the test's literals, not values computed by the route.
- **Fails on the break.** With the break (with no aggregates table the route answers that the run was triggered, with no row written), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/142 on voc-lead's carry of voc-mp-e's 5e0a7379b as 7.234.00 (tree ce7e095d, at f89cd5cd8), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/156 on voc-lead's carry of 7.245.00 (tree 63a6030d, at 5e5041841): the release edits this file, which moved its digest; the test is unchanged. The Break, Red and Green above are this run's.
