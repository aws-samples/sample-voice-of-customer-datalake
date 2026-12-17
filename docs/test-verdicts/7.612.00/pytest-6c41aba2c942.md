---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_status_step_reads_the_jobs_outcome_and_counts_only[found]
digest: eb3edc721c41447974949dcc17363c839891044d50cc0778733018cc5b6a576f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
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
@@ -66,7 +66,7 @@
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
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py F       [100%]
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py:200: in test_the_status_step_reads_the_jobs_outcome_and_counts_only
E   AssertionError: assert {'status': 'f...es_erased': 0} == {'status': 'f...es_erased': 0}
E     
E     Omitting 2 identical items, use -vv to show
E     Right contains 1 more item:
E     {'error': 'Stopped: frozen'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_status_step_reads_the_jobs_outcome_and_counts_only[found]
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `erase_gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** The status step reads the jobs outcome and counts only.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the status step's fields no longer include the job's error), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
