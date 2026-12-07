---
item: 7.425.00
test: voc-datalake/lambda/shared/test/test_migration_job_runs.py::test_m1s_job_runs_are_a_kind_of_work_that_refuses_while_one_runs
digest: d7a7f8c1e5e7b676a213f3531852501b55ca74161245ae3856661cfba3aad4d3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k
sha: f260f3b6c
tree: cca153431ac931ec58d47cdef2107e3df106acd8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M1 item 6's last slice: M1 reads the scheduled jobs' run rows, so scheduled_job_runs is no longer one of its declared refusals.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_job_runs.py::test_m1s_job_runs_are_a_kind_of_work_that_refuses_while_one_runs
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 24's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 78db8383a, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

`job_runs` is not one of M1's kinds of work, so a job's run under way never refuses M1.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -78,7 +78,7 @@
 PLAN_LIVE: Final = ('approved', 'running')
 #: The kinds of work, in the report's order.
 WORK: Final = ('jobs', 'agent_runs', 'plans', 'product_extracts', 'product_docs', 'memory_imports', 'erasures',
-               'reprocess', 'runs', 'executions', 'import_files', 'scheduled_runs', 'job_runs')
+               'reprocess', 'runs', 'executions', 'import_files', 'scheduled_runs')
 
 
 def work_verdict(counts: Mapping[str, int | None]) -> tuple[bool, str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_job_runs.py F             [100%]
voc-datalake/lambda/shared/test/test_migration_job_runs.py:57: in test_m1s_job_runs_are_a_kind_of_work_that_refuses_while_one_runs
E   AssertionError: assert 'job_runs' in ('jobs', 'agent_runs', 'plans', 'product_extracts', 'product_docs', 'memory_imports', ...)
E    +  where ('jobs', 'agent_runs', 'plans', 'product_extracts', 'product_docs', 'memory_imports', ...) = <module 'migration_quiet' from '<scratch>/voc-datalake/scripts/workspaces/migration_quiet.py'>.WORK
FAILED voc-datalake/lambda/shared/test/test_migration_job_runs.py::test_m1s_job_runs_are_a_kind_of_work_that_refuses_while_one_runs
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_job_runs.py .             [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_job_runs.py .             [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_job_runs.py .             [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** M1s job runs are a kind of work that refuses while one runs.
- **Real path.** The real M1 reader (shared/scheduled_runs.py live_runs, migration_quiet.py job_runs_live and its work verdict) against moto, and migrate_default.py's declared list as it ships; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys and outcomes are the test's literals, rows read back from moto or the shipped files' own lines, not values the code under test computed.
- **Fails on the break.** With the break (`job_runs` is not one of M1's kinds of work, so a job's run under way never refuses M1), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 24 as 7.425.00 (at 78db8383a, tree fec66c02), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.425.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
