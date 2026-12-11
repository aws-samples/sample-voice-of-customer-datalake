---
item: 7.234.00
test: voc-datalake/lambda/api/test/test_integrations_handler_mutation.py::TestRunningASource::test_no_aggregates_table_is_a_500_and_nothing_runs
digest: fde9c9593cab57880746b3751de18904eace9a81afccc9909beb95cc67c70bf0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 688a5a0a4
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
@@ -1070,7 +1070,7 @@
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
E   AssertionError: assert (200, {'succe...00_fd465748'}) == (500, {'succe... Try again.'})
E     
E     At index 0 diff: 200 != 500
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_integrations_handler_mutation.py::TestRunningASource::test_no_aggregates_table_is_a_500_and_nothing_runs
============================== 1 failed in 0.58s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_integrations_handler_mutation.py::TestRunningASource::test_no_aggregates_table_is_a_500_and_nothing_runs
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **Tests the item.** No aggregates table is a 500 and nothing runs.
- **Real path.** The real route (`integrations_handler`'s app resolving `POST /sources/{source}/run`), with the aggregates table, the Lambda client and the logger stubbed or, in the workspace case, the moto world of the operator-route suite; nothing of the route's own logic mocked.
- **Not a tautology.** The expected status, body and calls are the test's literals, not values computed by the route.
- **Fails on the break.** With the break (with no aggregates table the route answers that the run was triggered, with no row written), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/142 on voc-lead's carry of voc-mp-e's 5e0a7379b as 7.234.00 (tree ce7e095d, at f89cd5cd8), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/156 on voc-lead's carry of 7.245.00 (tree 63a6030d, at 5e5041841): the release edits this file, which moved its digest; the test is unchanged. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.234.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
