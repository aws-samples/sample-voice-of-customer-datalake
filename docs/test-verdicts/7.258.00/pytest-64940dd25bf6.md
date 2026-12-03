---
item: 7.258.00
test: voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_flip_is_the_servers
digest: f48e2f9223d633c4bd846250f49a8bcf66e4ab00e8fed99d8d47cca4e1b34a5d
verdict: ACCEPT
evaluator: voc-eval/172
author: voc-mp-d/author
sha: c1234825a
tree: 6d907a1fd7844e49b523e4f90fe32a0720aeb851
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A plan approved in a workspace that still shares the deployment's data no longer creates the deployment's agent or flow: its create_agent, create_workflow and duplicate_workflow steps fail for good with the server's sentence, nothing sent; in the default workspace, outside one and after the flip they go on; the copy's flip is the server's; voc-plan-step may read a workspace's META only as pk, sk and slug.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_flip_is_the_servers
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c1234825a, the carry's base.

## Break

The copy says the flip has happened.

```diff
diff --git a/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts b/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
--- a/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
@@ -27,7 +27,7 @@
 
 /** Whether the deployment's rows are split into workspaces yet: LOCKSTEP with lambda/shared/project_request_scope.py
  *  `RESOLVE` (false until the flip, 3h-S12; the flip changes both in one commit). */
-const DEPLOYMENT_RESOLVED = false;
+const DEPLOYMENT_RESOLVED = true;
 
 /** LOCKSTEP with lambda/shared/workspace_ids.py `DEFAULT_WORKSPACE_SLUG`. */
 const DEFAULT_WORKSPACE_SLUG = 'default';
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py F             [100%]
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py:31: in test_its_flip_is_the_servers
E   AssertionError: assert 'true' == 'false'
E     
E     - false
E     + true
FAILED voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_flip_is_the_servers
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `deployment-shared.ts` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py .             [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py .             [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py .             [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Its flip is the server's.
- **Real path.** The real plan step (`plan-step/deployment-shared.ts`, `write-step.ts`) through runPlanStep and the real sharing read, the CDK stack synthesised, and the server's constants; nothing of the refusal under test mocked.
- **Not a tautology.** The expected flip is the server's own constant, read, not computed.
- **Fails on the break.** With the break (the copy says the flip has happened), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/172 on voc-lead's carry of voc-mp-d's 61ed27226 + 98c58471e as 7.258.00 (tree 6d907a1f, at c1234825a), the first record of this test.
