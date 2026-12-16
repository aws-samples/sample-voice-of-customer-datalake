---
item: 7.581.00
test: voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_the_skipping_jobs_are_the_named_skips
digest: d38b5302088db91f21c76ca7caefc7dd0946b10ce0709f7186d98c608725f866
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice C1 (7.581.00, voc-mp-d's working 7.598.00; docs/multi-workspace.md (e4), "The scheduled jobs"): after the cut-over's mark, every scheduled job leaves the deployment's branch, not only while frozen (the ingestion ticks, Radar, the memory scanner and retention, the brief dispatch, the heartbeat, the adoption rollup), through `shared/migration_mark.deployment_branch_closed` (the freeze, then the mark, uncached; any mark row is moved; a failed read raises); each role reads the mark; the cost rollup reads the freeze alone and keeps writing `DEPLOYMENT#COST`; the heartbeat's default pass runs only in the workspace the mark names.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_the_skipping_jobs_are_the_named_skips
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

SCHEDULE_SKIPS names a skip that no handler implements. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -393,7 +393,7 @@
 SCHEDULE_SKIPS: Final[frozenset[str]] = frozenset({
     'RadarScanWorkerRadarScanSchedule', 'MemoryWorkersMemoryScannerSchedule', 'MemoryWorkersMemoryRetentionSchedule',
     'BriefingWorkerDispatchSchedule', 'AgentRuntimeAgentHeartbeatSchedule', 'CostRollupWorkerCostRollupSchedule',
-    'AdoptionRollupWorkerAdoptionRollupSchedule',
+    'AdoptionRollupWorkerAdoptionRollupSchedule', 'ExtraWorkerExtraSchedule',  # voc-eval2 break
 })
 #: The plugins' folders: each plugin's ingestion tick skips the deployment's branch while frozen
 #: (plugins/_shared/base_ingestor.py ``run_in_workspace``, 3h-M3s-1).
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py:168: in test_the_skipping_jobs_are_the_named_skips
E   AssertionError: assert {'AdoptionRol...chedule', ...} == frozenset({'A...hedule', ...})
E     
E     Extra items in the right set:
E     'ExtraWorkerExtraSchedule'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_the_skipping_jobs_are_the_named_skips
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py .       [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py .       [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py .       [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (migration_quiet.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (a break of the rule) it fails at its own assertion: assert set(SKIPPING_JOBS) == quiet.SCHEDULE_SKIPS fails because of the extra name.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
