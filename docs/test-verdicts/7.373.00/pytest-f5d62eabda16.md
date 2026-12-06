---
item: 7.373.00
test: voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_plugins_tick_skips_the_deployment[ScheduleWebscraper]
digest: e24c50da15ebf5a1f96d54767c65bf394d386eca157641706f8837984db4e25b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_plugins_tick_skips_the_deployment[ScheduleWebscraper]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

The plugins' ticks are not among M1's default skips.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -341,7 +341,7 @@
 def default_skips() -> frozenset[str]:
     """The schedules that skip the deployment's branch while frozen: ``SCHEDULE_SKIPS`` and every plugin's tick
     (``ingest_schedule_names``)."""
-    return SCHEDULE_SKIPS | ingest_schedule_names()
+    return SCHEDULE_SKIPS
 
 
 @dataclass(frozen=True)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py:52: in test_each_plugins_tick_skips_the_deployment
E   AssertionError: assert 'ScheduleWebscraper' in frozenset({'MemoryWorkersMemoryRetentionSchedule', 'MemoryWorkersMemoryScannerSchedule', 'RadarScanWorkerRadarScanSchedule'})
E    +  where frozenset({'MemoryWorkersMemoryRetentionSchedule', 'MemoryWorkersMemoryScannerSchedule', 'RadarScanWorkerRadarScanSchedule'}) = <function default_skips at 0xf79aca2ec930>()
E    +    where <function default_skips at 0xf79aca2ec930> = <module 'migration_quiet' from '<scratch>/voc-datalake/scripts/workspaces/migration_quiet.py'>.default_skips
FAILED voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_plugins_tick_skips_the_deployment[ScheduleWebscraper]
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py .       [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py .       [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py .       [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each plugins tick skips the deployment.
- **Real path.** The real freeze read, the ingestion tick (`plugins/_shared/base_ingestor.py`, each plugin's handler) and M1's schedules check (`scripts/workspaces/migration_quiet.py`), against table doubles and the checkout; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the plugins' ticks are not among M1's default skips), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.373.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
