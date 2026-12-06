---
item: 7.373.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_a_tick_without_the_workspaces_table_cannot_tell_and_raises_after_the_fan_out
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_a_tick_without_the_workspaces_table_cannot_tell_and_raises_after_the_fan_out
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

A tick with no WORKSPACES_TABLE reads as not frozen and runs.

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -167,7 +167,7 @@
     consistent GetItem of ``MIGRATION#freeze``, its keys). A tick without ``WORKSPACES_TABLE`` cannot tell, so it
     raises, as a failed read does: never read as not frozen."""
     if not WORKSPACES_TABLE:
-        raise ConfigurationError("The scheduled tick needs WORKSPACES_TABLE to read the migration's freeze")
+        return False
     return deployment_frozen(_workspaces_table())
 
 
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py F         [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py:96: in test_a_tick_without_the_workspaces_table_cannot_tell_and_raises_after_the_fan_out
E   Failed: DID NOT RAISE ConfigurationError
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_a_tick_without_the_workspaces_table_cannot_tell_and_raises_after_the_fan_out
========================= 1 failed, 1 warning in 0.11s =========================
```

## Green

After `base_ingestor.py` was copied back and compared byte-identical:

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
========================= 1 passed, 1 warning in 0.09s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A tick without the workspaces table cannot tell and raises after the fan out.
- **Real path.** The real freeze read, the ingestion tick (`plugins/_shared/base_ingestor.py`, each plugin's handler) and M1's schedules check (`scripts/workspaces/migration_quiet.py`), against table doubles and the checkout; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a tick with no WORKSPACES_TABLE reads as not frozen and runs), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.373.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's. The test file is the train's landing fix's, mirrored byte for byte from voc-lead's tree beside the frozen commit (types only: a `cast`, a `Generator` annotation; no assertion changed).
