---
item: 7.194.00
test: voc-datalake/lambda/api/test/test_jobs_workspace.py::test_another_workspaces_member_gets_a_missing_projects_404_for_its_jobs[extract]
digest: d738f8dd2bd3389f8c994d23f88881db6d8b2187c28f57b2ae6035c7291a64b4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 5d114b8f9
tree: 49953510d5275323eb1bbd0a3bfd2e285b99d4b3
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's jobs and the Product tab's extract take their workspace (3h-S8, part 1), behind the projects seam: with
`RESOLVE` on, a member's job list and a job's status read their workspace's rows, and the extract starts its
document-generator job there (its row, lock and counters the workspace's, its event naming the workspace). With the
seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_jobs_workspace.py::test_another_workspaces_member_gets_a_missing_projects_404_for_its_jobs[extract]'
```

A re-evaluation after the carry: 7.139.00 was accepted on 6f8c7adfb and carried onto 7.193.00 as 7.194.00, with
conflicts merged in `projects_handler.py` and `product_proposals.py`. The command was run on a scratch tree at
5d114b8f9 whose `voc-datalake/lambda` was made equal to the carried staged tree (`diff -rq` empty, caches aside).
`-c`, `--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The extract taken out of the threaded job routes (so refused in a workspace by name, as before this release), in the
scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -335,3 +335,3 @@
 JOB_ROUTES: Final = frozenset({
-    ('GET', f'{_P}/jobs'), ('GET', f'{_P}/jobs/<job_id>'), ('POST', f'{_P}/product-extract'),
+    ('GET', f'{_P}/jobs'), ('GET', f'{_P}/jobs/<job_id>'),
 })
```

Also tried, and green, not a gap in this test: `_started_job`'s precheck moved before `_require_project_exists`. For
B's admin in B, the route's gate already answers the 404 from B's (empty) view of A's project, before
`_started_job` runs, so that existence check is not on this path.

## Red

```
_ test_another_workspaces_member_gets_a_missing_projects_404_for_its_jobs[extract] _
<scratch>/voc-datalake/lambda/api/test/test_jobs_workspace.py:115: in test_another_workspaces_member_gets_a_missing_projects_404_for_its_jobs
    assert (refused[0], refused) == (404, nowhere)
E   AssertionError: assert (500, (500, {... occurred.'})) == (404, (500, {... occurred.'}))
E     
E     At index 0 diff: 500 != 404
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_jobs_workspace.py::test_another_workspaces_member_gets_a_missing_projects_404_for_its_jobs[extract]
============================== 1 failed in 0.80s ===============================
```

## Green

Restored from a byte copy (`cmp` equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_jobs_workspace.py::test_another_workspaces_member_gets_a_missing_projects_404_for_its_jobs[extract]
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

## Reasons

- **tests_item**: B's admin, in B, starting an extract on A's project gets exactly what a project id that exists
  nowhere gets (a 404), nothing is written and no job is started. A's project cannot be told apart from a missing one
  from another workspace.
- **real_path**: the real middleware, gate and route over moto's tables; the generator's invoke is the one recorder.
- **fails_on_break**: with the extract refused by name in a workspace, the answer is a 500, red at its own assertion.
- **not_tautology**: the 404 is a literal, and the comparison answer is the route's own for an unknown id.
- **stable_3x**: three green runs, with no clock or sleep.
- **runs_in_gate**: a parametrized module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
