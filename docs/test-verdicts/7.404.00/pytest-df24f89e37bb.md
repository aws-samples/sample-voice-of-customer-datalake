---
item: 7.404.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py::test_a_scheduled_run_records_itself_before_it_fetches
digest: b3c4d0acb53a21505a2d5846403eb6f44f727b78a85291d2b5e32b5793fb05cd
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M1 item 5, scheduled_ingestor_runs: a deployment-wide scheduled ingestor run records itself, so the migration's dry run sees one under way.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py::test_a_scheduled_run_records_itself_before_it_fetches
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

A scheduled run's row key no longer starts with its start time.

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -755,7 +755,7 @@
         if self.execution_id or self.scope is not None or not self.aggregates_table:
             return True
         started = now_iso()
-        key = {'pk': f'{SCHEDULED_RUN_PREFIX}{self.source_platform}', 'sk': f'{started}#{secrets.token_hex(4)}'}
+        key = {'pk': f'{SCHEDULED_RUN_PREFIX}{self.source_platform}', 'sk': f'{secrets.token_hex(4)}#{started}'}
         try:
             self.aggregates_table.put_item(
                 {**key, 'status': 'running', 'started_at': started,
```

## Red

```
____________ test_a_scheduled_run_records_itself_before_it_fetches _____________
<scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py:54: in test_a_scheduled_run_records_itself_before_it_fetches
    assert (item['status'], item['sk'].startswith(item['started_at'])) == ('running', True)
E   AssertionError: assert ('running', False) == ('running', True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py::test_a_scheduled_run_records_itself_before_it_fetches
============================== 1 failed in 0.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py::test_a_scheduled_run_records_itself_before_it_fetches
============================== 1 passed in 0.09s ===============================
```

```
============================== 1 passed in 0.09s ===============================
```

```
============================== 1 passed in 0.08s ===============================
```

## Reasons

- **Tests the item.** A scheduled run records itself before it fetches.
- **Real path.** The real ingestion tick (`plugins/_shared/base_ingestor.py`) and M1's reader of its run rows (`scripts/workspaces/migration_quiet.py`), against table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a scheduled run's row key no longer starts with its start time), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.404.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.404.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.404.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
