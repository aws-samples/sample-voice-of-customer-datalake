---
item: 7.194.00
test: voc-datalake/lambda/api/test/test_jobs_workspace.py::test_another_workspaces_member_gets_a_missing_projects_404_for_its_jobs[extract]
digest: b7fe80038724c9a1cc6aa280fdfef86aa3e910a085a2e77b5458dd1ccfb89d3f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

The extract taken out of the threaded job routes (so refused in a workspace by name, as before this release).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -343,7 +343,7 @@
 #: its document-generator job there, its event naming the workspace (``_job_event``). Every other job's start stays
 #: refused here by name, and its worker refuses the work too (shared/jobs.py ``job_handler``).
 JOB_ROUTES: Final = frozenset({
-    ('GET', f'{_P}/jobs'), ('GET', f'{_P}/jobs/<job_id>'), ('POST', f'{_P}/product-extract'),
+    ('GET', f'{_P}/jobs'), ('GET', f'{_P}/jobs/<job_id>'),
 })
 
 #: The three feedback assists (3h-S8, part 2): the PR/FAQ autofill, the document brief and the research questions
```

## Red

```
_ test_another_workspaces_member_gets_a_missing_projects_404_for_its_jobs[extract] _
<scratch>/voc-datalake/lambda/api/test/test_jobs_workspace.py:115: in test_another_workspaces_member_gets_a_missing_projects_404_for_its_jobs
    assert (refused[0], refused) == (404, nowhere)
E   AssertionError: assert (409, (409, {...kspace_yet'})) == (404, (409, {...kspace_yet'}))
E     
E     At index 0 diff: 409 != 404
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_jobs_workspace.py::test_another_workspaces_member_gets_a_missing_projects_404_for_its_jobs[extract]
============================== 1 failed in 1.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_jobs_workspace.py::test_another_workspaces_member_gets_a_missing_projects_404_for_its_jobs[extract]
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 1.08s ===============================
```

```
============================== 1 passed in 1.09s ===============================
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
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.194.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
