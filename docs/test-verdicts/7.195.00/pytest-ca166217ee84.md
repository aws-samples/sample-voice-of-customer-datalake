---
item: 7.195.00
test: voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_started_assist_completes_in_the_worker_in_its_workspace[questions]
digest: 8dae729639424cb3cbccd8c32829fbe6c3b4d887fbddaf6ef2993cd1ed5b157f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e47b74861
tree: aa1cb7fd51fd98c0428bf6f0d1922a75d80aa24d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The three feedback assists (PR/FAQ autofill, a document's brief, research questions) take their workspace (3h-S8 part
2), behind the projects seam. With `RESOLVE` on, a member's assist:
- starts its job in their workspace;
- reads that workspace's project, feedback (its date, category and channel partitions), labels and product context;
- carries their category scope;
- completes in the worker in that workspace.

With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_started_assist_completes_in_the_worker_in_its_workspace[questions]'
```

A re-evaluation after the carry: 7.145.00 was accepted on 6f8c7adfb and carried onto 7.194.00 as 7.195.00. The test's
digest moved because its file's import chain changed at the new base (test_jobs_workspace.py and
test_product_routes_workspace.py, 7.194.00's). The command was run on a scratch tree at b25731f33 whose
`voc-datalake/lambda` was made equal to the carried staged tree (`diff -rq` empty, caches aside). `-c`, `--rootdir` and
the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The worker hands an `in_scope` work no scope (it runs as the deployment's whatever its job's workspace), in the
scratch tree:

```diff
--- a/voc-datalake/lambda/shared/assist_jobs.py
+++ b/voc-datalake/lambda/shared/assist_jobs.py
@@ -334,2 +334,2 @@
     config = dict(row.get('config') or {})
-    return work.run(config, workspace) if work.in_scope else work.run(config)
+    return work.run(config, None) if work.in_scope else work.run(config)
```

## Red

```
__ test_a_started_assist_completes_in_the_worker_in_its_workspace[questions] ___
<scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py:174: in test_a_started_assist_completes_in_the_worker_in_its_workspace
    assert assist_jobs.run(event, projects_handler.ASSIST_WORK) == {'status': assist_jobs.COMPLETED}
E   AssertionError: assert {'status': 'failed'} == {'status': 'completed'}
E     
E     Differing items:
E     {'status': 'failed'} != {'status': 'completed'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_started_assist_completes_in_the_worker_in_its_workspace[questions]
============================== 1 failed in 0.81s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_started_assist_completes_in_the_worker_in_its_workspace[questions]
============================== 1 passed in 0.82s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

## Reasons

- **tests_item**: the route's own event, handed to the worker, completes. Its model calls are counted to A, its outcome
  lands on A's row as `completed`, and the prompt holds A's review.
- **real_path**: the real route, then the real `assist_jobs.run` (claim, the registered work, the outcome) over moto's
  tables. The invoke and the model are the recorders at the edges. `message_scope` is wrapped, not replaced.
- **fails_on_break**: with the work run as the deployment's, A's project is not found there and the job fails, red at
  its own assertion.
- **not_tautology**: the expected status, workspace, key and phrase are literals.
- **stable_3x**: three green runs, with no sleep.
- **runs_in_gate**: a parametrized module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
