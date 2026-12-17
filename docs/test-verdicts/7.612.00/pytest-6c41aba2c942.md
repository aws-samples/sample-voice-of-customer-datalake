---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_status_step_reads_the_jobs_outcome_and_counts_only[found]
digest: ec849f17aa4a86cc2bb6d02b85aa971978b3e92d4a9847e5c90ebe10932fdefd
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ab314f6812627aaad5376a2c10408a43b9527db3
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1, release (ii): the operator's command that starts 7.611.00's erase_gone_copies, its docs and M3's runbook step.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_status_step_reads_the_jobs_outcome_and_counts_only[found]'
```



## Break

The status step's fields no longer include the job's error.

```diff
diff --git a/voc-datalake/scripts/workspaces/erase_gone_copies.py b/voc-datalake/scripts/workspaces/erase_gone_copies.py
--- a/voc-datalake/scripts/workspaces/erase_gone_copies.py
+++ b/voc-datalake/scripts/workspaces/erase_gone_copies.py
@@ -67,7 +67,7 @@
 NO_JOB: Final = 'no_job'
 BAD_JOB: Final = 'bad_job'
 #: What the status step reads of the job's row (its outcome and counts, never a key).
-JOB_FIELDS: Final = ('status', 'error', 'delta', 'created_at', 'started_at', 'finished_at', 'progress_at', 'phase',
+JOB_FIELDS: Final = ('status', 'delta', 'created_at', 'started_at', 'finished_at', 'progress_at', 'phase',  # voc-eval break
                      *gone_copies.COUNTERS)
 REPORT_NAME: Final = 'migrate-erase-gone-copies'
 FROZEN: Final = 'frozen'
```

## Red

```
______ test_the_status_step_reads_the_jobs_outcome_and_counts_only[found] ______
<scratch>/voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py:204: in test_the_status_step_reads_the_jobs_outcome_and_counts_only
    assert report['job'] == {'status': 'failed', 'error': 'Stopped: frozen', 'gone_copies_erased': 0}
E   AssertionError: assert {'status': 'f...es_erased': 0} == {'status': 'f...es_erased': 0}
E     
E     Omitting 2 identical items, use -vv to show
E     Right contains 1 more item:
E     {'error': 'Stopped: frozen'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_status_step_reads_the_jobs_outcome_and_counts_only[found]
============================== 1 failed in 1.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_status_step_reads_the_jobs_outcome_and_counts_only[found]
============================== 1 passed in 1.70s ===============================
```

```
============================== 1 passed in 1.74s ===============================
```

```
============================== 1 passed in 1.71s ===============================
```

## Reasons

- **Tests the item.** The status step reads the jobs outcome and counts only.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the status step's fields no longer include the job's error), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
