---
item: 7.373.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_while_frozen_the_tick_fans_out_then_skips_its_deployment_wide_run
digest: 2e88c28efb4b3a9f3bb9e4a5db811c5728ad5ac05afac5fbbfa036a35adbcfe3
verdict: ACCEPT
evaluator: voc-eval/240
author: voc-mp-d/author
sha: 1454d1a9e
tree: a272131cb28734abf6d7b950c1aa7d208d682370
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The migration's freeze row and the first scheduled job that skips the deployment's branch while it is set (3h-M3s-1, "The scheduled jobs" in quiescence): each plugin's ingestion tick.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_while_frozen_the_tick_fans_out_then_skips_its_deployment_wide_run
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

The freeze row is never read as set.

```diff
diff --git a/voc-datalake/lambda/shared/migration_freeze.py b/voc-datalake/lambda/shared/migration_freeze.py
--- a/voc-datalake/lambda/shared/migration_freeze.py
+++ b/voc-datalake/lambda/shared/migration_freeze.py
@@ -26,4 +26,4 @@
     (never read as not frozen: a job that cannot tell skips nothing silently, it fails and is retried)."""
     response = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,
                                    ProjectionExpression=', '.join(FREEZE_READ_ATTRIBUTES))
-    return bool(response.get('Item'))
+    return False
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py F         [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py:63: in test_while_frozen_the_tick_fans_out_then_skips_its_deployment_wide_run
E   AssertionError: Expected 'info' to be called once. Called 0 times.
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_while_frozen_the_tick_fans_out_then_skips_its_deployment_wide_run
========================= 1 failed, 1 warning in 0.11s =========================
```

## Green

After `migration_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py .         [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py .         [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py .         [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** While frozen the tick fans out then skips its deployment wide run.
- **Real path.** The real freeze read, the ingestion tick (`plugins/_shared/base_ingestor.py`, each plugin's handler) and M1's schedules check (`scripts/workspaces/migration_quiet.py`), against table doubles and the checkout; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a tick runs its deployment-wide run while the freeze is set), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.373.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's. The test file is the train's landing fix's, mirrored byte for byte from voc-lead's tree beside the frozen commit (types only: a `cast`, a `Generator` annotation; no assertion changed).
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.373.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's. The test file is the landing fix's, mirrored byte for byte from voc-lead's tree beside the frozen commit (types only). The break is in the freeze read the tick calls, shared/migration_freeze.py: the gate does not count plugins/ (the tick's own code) as product code.
