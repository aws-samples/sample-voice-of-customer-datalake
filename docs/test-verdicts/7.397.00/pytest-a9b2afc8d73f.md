---
item: 7.397.00
test: voc-datalake/lambda/api/test/test_prototype_build_workspace.py::test_a_base_only_the_deployments_project_holds_is_refused_and_no_job_starts
digest: 8662e8f3d93fa5d7a16f9bf03729b54ed72aad26b699150d8fd2c132230fe2a5
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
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
index d80bfef38..787b02ec2 100644
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -5702,7 +5702,7 @@ def api_build_prototype(project_id: str):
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

The test file run on this break; its section, red at its own assertion:

```
_ test_a_base_only_the_deployments_project_holds_is_refused_and_no_job_starts __
voc-datalake/lambda/api/test/test_prototype_build_workspace.py:151: in test_a_base_only_the_deployments_project_holds_is_refused_and_no_job_starts
    _refused_before_any_job(world, 'base_prototype_id', DEPLOYMENT_ONLY_PROTOTYPE)
voc-datalake/lambda/api/test/test_prototype_build_workspace.py:128: in _refused_before_any_job
    assert status == 404, answer
E   AssertionError: {'success': True, 'job_id': 'job_c360164678264f5d', 'status': 'pending', 'message': 'Prototype build started.', ...}
E   assert 200 == 404

FAILED voc-datalake/lambda/api/test/test_prototype_build_workspace.py::test_a_base_only_the_deployments_project_holds_is_refused_and_no_job_starts
========================= 1 failed, 14 passed in 3.81s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_build_workspace.py .         [100%]

============================== 1 passed in 0.92s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_build_workspace.py .         [100%]

============================== 1 passed in 0.93s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_build_workspace.py .         [100%]

============================== 1 passed in 0.94s ===============================
```

## Reasons

`test_a_base_only_the_deployments_project_holds_is_refused_and_no_job_starts`: as its name says. Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
