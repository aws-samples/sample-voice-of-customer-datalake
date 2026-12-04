---
item: 7.196.00
test: voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_members_document_assist_starts_its_job_in_their_workspace[revise]
digest: 5060bd4059aecf0b4094fd32c099cd18867e9a5ff58e0f2b299cf8518ef4cea2
verdict: ACCEPT
evaluator: voc-eval/221
author: voc-mp-d/author
sha: 2c21dbb4c
tree: 70fee7cb4fa23d12dc33750fe590d17aa5af61b4
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A document's two assists take their workspace (3h-S8 part 3), behind the projects seam: with `RESOLVE` on, a member's persona review asks their workspace's personas (or its company library) and files its comments in the document's series there, and "Revise from comments" reads that workspace's threads and evidence and writes its version and marks there; a proposal's save reads its pass in the same workspace. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_members_document_assist_starts_its_job_in_their_workspace[revise]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The assist's worker event names no workspace (`workspace=None` where the start hands the request's scope to the job store), so the job row is A's but its event does not name A.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -824,7 +824,7 @@
     started = assist_jobs.start(
         project_pk(project_id, workspace=scope.workspace), job_type, config,
         worker_function=assist_jobs.worker_function(),
-        initiated_by=_request_caller().subject, project_id=project_id, workspace=scope.context,
+        initiated_by=_request_caller().subject, project_id=project_id, workspace=None,
     )
     return assist_jobs.accepted(started)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_document_assists_workspace.py:186: in test_a_members_document_assist_starts_its_job_in_their_workspace
E   AssertionError: assert (202, [('WS#w...00')], [None]) == (202, [('WS#w...2Y4A5B6C7D8'])
E     
E     At index 2 diff: [None] != ['ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8']
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_members_document_assist_starts_its_job_in_their_workspace[revise]
========================= 1 failed, 1 warning in 0.88s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A's editor starts a revise in A: 202, the job row in A's partition, the event naming A.
- **Real path.** The projects API runs end to end through the seam, the workspace resolver and the project gate over moto tables (the store edge), each scope with its own document, series, personas and feedback; the worker's run and the model calls are driven or recorded by the suite. `RESOLVE` is turned on by the fixture, as the flip will.
- **Not a tautology.** The expected statuses, keys and texts are literals of the test or rows read back from the tables, not values the code under test computed.
- **Fails on the break.** With the event naming no workspace, the job row is A's but the event is not (line 186).
- **Stable.** Green 3/3 after the restore (and its file, 22 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/45 after the author reshaped this suite for pyright and jscpd (its own world dataclass, the fixture's patches in a loop, five cases reworded with the same checks), so the digest moved: the Break is the same, and the Red and Green above are this run's.
- **Judged again** by voc-eval/45 after the author reshaped this suite (pyright, jscpd). The reworded test reads `answer["job_id"]` inside its expected tuple, so the first break (the job row written in the deployment's partition) is now red only as a KeyError when the start fails, before the comparison. This break lets the start succeed and is red at the test's own assertion; the Break, Red and Green above are this run's. A nit for the author: `answer.get("job_id")` would let a failing start count too.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
