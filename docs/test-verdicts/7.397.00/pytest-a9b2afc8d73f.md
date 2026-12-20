---
item: 7.397.00
test: voc-datalake/lambda/api/test/test_prototype_build_workspace.py::test_a_base_only_the_deployments_project_holds_is_refused_and_no_job_starts
digest: aa7e7cfd7f03d5560620b96c1b1e0c00950b8708d205e742c76a5a9b546053df
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: d127bfa7c
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A prototype is built in its workspace (3h-S7's build, docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_build_workspace.py::test_a_base_only_the_deployments_project_holds_is_refused_and_no_job_starts
```

## Break

`project_id, 'PROTOTYPE#', body.get('base_prototype_id'), 'base_prototype_id', workspace=workspace,` made `workspace=None` (the deployment's) in `voc-datalake/lambda/api/projects_handler.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -5738,7 +5738,7 @@
         # model built without ever seeing the prototype it supposedly revises,
         # after a billed multi-minute Bedrock call.
         'base_prototype_id': _validated_source_id(
-            project_id, 'PROTOTYPE#', body.get('base_prototype_id'), 'base_prototype_id', workspace=workspace,
+            project_id, 'PROTOTYPE#', body.get('base_prototype_id'), 'base_prototype_id', workspace=None,
         ),
         # Optional aiming: build from THESE documents instead of the newest of
         # each type. Validated before the job exists, so a bad id costs a 4xx
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_build_workspace.py F         [100%]
voc-datalake/lambda/api/test/test_prototype_build_workspace.py:151: in test_a_base_only_the_deployments_project_holds_is_refused_and_no_job_starts
voc-datalake/lambda/api/test/test_prototype_build_workspace.py:128: in _refused_before_any_job
E   AssertionError: {'success': True, 'job_id': 'job_ab05f809c67b4eda', 'status': 'pending', 'message': 'Prototype build started.', ...}
E   assert 200 == 404
FAILED voc-datalake/lambda/api/test/test_prototype_build_workspace.py::test_a_base_only_the_deployments_project_holds_is_refused_and_no_job_starts
========================= 1 failed, 1 warning in 1.02s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_build_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_build_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_build_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.95s =========================
```

## Reasons

`test_a_base_only_the_deployments_project_holds_is_refused_and_no_job_starts`: as its name says. Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.397.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.397.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.397.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
