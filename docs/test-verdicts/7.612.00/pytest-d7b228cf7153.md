---
item: 7.612.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_the_worker_runs_the_job_row_the_operators_command_writes
digest: 0e44dfe06e5aee461ea998a8e34ae224f3cd530c5dbfefcbfc1ea45104669c06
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_the_worker_runs_the_job_row_the_operators_command_writes
```



## Break

The command's job row names its workspace lower-cased.

```diff
diff --git a/voc-datalake/scripts/workspaces/erase_gone_copies.py b/voc-datalake/scripts/workspaces/erase_gone_copies.py
--- a/voc-datalake/scripts/workspaces/erase_gone_copies.py
+++ b/voc-datalake/scripts/workspaces/erase_gone_copies.py
@@ -139,5 +139,5 @@
 def job_row(ws: str, job_id: str, *, delta: str, legal_basis: str, operator: str, at: str) -> dict[str, Any]:
     """The job's queued row in default's erasure job partition: what it runs and why, who started it, never a key."""
     return {**job_key(job_id, scope_from_message({'workspace_id': ws})), 'job_id': job_id, 'status': 'queued',
-            'workspace_id': ws, 'kind': gone_copies.MODE, 'delta': delta, 'legal_basis': legal_basis,
+            'workspace_id': ws.lower(), 'kind': gone_copies.MODE, 'delta': delta, 'legal_basis': legal_basis,  # voc-eval break
             'started_by': operator, 'created_at': at}
```

## Red

```
________ test_the_worker_runs_the_job_row_the_operators_command_writes _________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:554: in test_the_worker_runs_the_job_row_the_operators_command_writes
    assert (result['status'], result['gone_copies_erased']) == ('completed', 1)
E   AssertionError: assert ('failed', 0) == ('completed', 1)
E     
E     At index 0 diff: 'failed' != 'completed'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_the_worker_runs_the_job_row_the_operators_command_writes
============================== 1 failed in 1.18s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_the_worker_runs_the_job_row_the_operators_command_writes
============================== 1 passed in 1.14s ===============================
```

```
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.27s ===============================
```

## Reasons

- **Tests the item.** The worker runs the job row the operators command writes.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the command's job row names its workspace lower-cased), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
