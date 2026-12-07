---
item: 7.404.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py::test_a_scheduled_run_records_itself_before_it_fetches
digest: 847e4de0dde98bba1b8225c9ab259ab90ffa8e1efc4c3adb8c25b5ca730455f0
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-j/author
sha: 43aa2230c
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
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
@@ -701,7 +701,7 @@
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
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py F  [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py:54: in test_a_scheduled_run_records_itself_before_it_fetches
E   AssertionError: assert ('running', False) == ('running', True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py::test_a_scheduled_run_records_itself_before_it_fetches
========================= 1 failed, 1 warning in 0.11s =========================
```

## Green

After `base_ingestor.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py .  [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py .  [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py .  [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A scheduled run records itself before it fetches.
- **Real path.** The real ingestion tick (`plugins/_shared/base_ingestor.py`) and M1's reader of its run rows (`scripts/workspaces/migration_quiet.py`), against table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a scheduled run's row key no longer starts with its start time), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.404.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
