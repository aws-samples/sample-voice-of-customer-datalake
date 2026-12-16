---
item: 7.580.00
test: voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_m1_counts_a_live_engineering_run_busy
digest: 8202af9e1e8d9afc313afe529a44109c6a4467b567d740c24f8adc5f1f7bc512
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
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

3g3-c Option A's rest, slice 2b: an erasure by email reaches the engineering copies M2 makes before M3's step 7, and M1 stops declaring `family_forms` (docs/multi-workspace.md, 3g3-c; TENETS.md D5). Outside a migration nothing changes. While a default migrates, the new `-c migrationDefault` (an operator's flag for the migration's window) gives the erasure its reach; without it an erasure that would reach the engineering data fails closed, and M2's two engineering steps (an operator's script) refuse.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_m1_counts_a_live_engineering_run_busy
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 57's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8df117e84.

## Break

M1's quiescence WORK drops engineering_runs, so a live engineering run is not counted busy.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -93,7 +93,7 @@
 #: keep (shared/voice_sessions.py ``LIVE_KEY``: ``live``, each session's expiry in epoch seconds; an entry the relay
 #: could not remove expires on its own), never the per-session rows (no TTL).
 WORK: Final = ('jobs', 'agent_runs', 'plans', 'product_extracts', 'product_docs', 'memory_imports', 'erasures',
-               'reprocess', 'runs', 'executions', 'import_files', 'scheduled_runs', 'job_runs', 'engineering_runs',
+               'reprocess', 'runs', 'executions', 'import_files', 'scheduled_runs', 'job_runs',  # voc-eval break
                'voice_sessions')
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py:57: in test_m1_counts_a_live_engineering_run_busy
E   AssertionError: assert 'engineering_runs' in ('jobs', 'agent_runs', 'plans', 'product_extracts', 'product_docs', 'memory_imports', ...)
E    +  where ('jobs', 'agent_runs', 'plans', 'product_extracts', 'product_docs', 'memory_imports', ...) = <module 'migration_quiet' from 'voc-datalake/scripts/workspaces/migration_quiet.py'>.WORK
E    +    where <module 'migration_quiet' from 'voc-datalake/scripts/workspaces/migration_quiet.py'> = <module 'migrate_default_tie' from 'voc-datalake/scripts/workspaces/migrate_default.py'>.quiet
FAILED voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_m1_counts_a_live_engineering_run_busy
========================= 1 failed, 1 warning in 0.55s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py . [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py . [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** M1 counts a live engineering run busy.
- **Real path.** The real retention handler (lambda/jobs/retention/handler.py, engineering_lineage.py, agent_memory.py, engineering_actors.py, runs.py) runs over moto's tables, and the migration's own scripts (scripts/workspaces/migrate_copy.py, migrate_default.py, migration_quiet.py) and the engineering handlers they guard run as the operator runs them; only the clock, the code host and the Lambda configuration lookup are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (m1's quiescence WORK drops engineering_runs: a live engineering run is not counted busy), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 57 as 7.580.00 (at 8df117e84, tree 54ab55a5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's c96f93058 and its fix b8691bb4e (as 7.601.00, a working number): this break or its refit to the fix's lines; the Red here is this run's.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.580.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own rule, refitted to today's code (its line moved or was rewritten); the Red and Green above are this run's.
