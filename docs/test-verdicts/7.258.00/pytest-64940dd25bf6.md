---
item: 7.258.00
test: voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_flip_is_the_servers
digest: c220b3cf9a0d0bf776a97056bdce81602060777a8e5cf17249466251f389e3b8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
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

The chat's and the plan step's flip says the deployment is split already (true), not the server's false.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts b/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
--- a/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
+++ b/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
@@ -20,7 +20,7 @@
 /** Whether the deployment's shared stores (the people, a board's Promote, the automations) are split into workspaces
  *  yet: LOCKSTEP with lambda/shared/project_request_scope.py `SHARED_STORES_SPLIT` (false until their own slices; the
  *  projects' switch, `RESOLVE`, never turns it). */
-const DEPLOYMENT_RESOLVED = false;
+const DEPLOYMENT_RESOLVED = true;
 
 /** Whether the projects are split into workspaces (3h-S12a-1): the deployment's switch, read once at start as
  *  lambda/shared/project_request_scope.py `RESOLVE` reads it (LOCKSTEP). With it on, a project's create is no shared
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py F             [100%]
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py:53: in test_its_flip_is_the_servers
E   AssertionError: assert 'true' == 'false'
E     
E     - false
E     + true
FAILED voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_flip_is_the_servers
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `workspace-sharing.ts` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py .             [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py .             [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py .             [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.41s =========================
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
- **Re-recorded** by voc-eval/185 on voc-lead's carry of voc-mp-e's 575c6c88f as 7.271.00 (tree a5c8783a, at e6235f5dd): the rule it reads moved to assistant/session/workspace-sharing.ts, so its file changed and its break moved with the constant. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/187 on voc-lead's carry of the workspace release (voc-mp-e's 575c6c88f with its fix) as 7.272.00 (tree 4ae161e0, at f1af504ab): the rule it reads moved to assistant/session/workspace-sharing.ts, so its file changed and its break moved with the constant. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.258.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 018f9f96 at 1538fac19 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19), for its own evaluator, voc-eval2: 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
