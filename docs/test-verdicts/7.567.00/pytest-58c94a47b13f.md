---
item: 7.567.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_release_check_that_cannot_read_the_functions_refuses
digest: 3c303c56173bd5ff7346425be1153d214132ce673af67edbbd8ff05a60d0f383
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice B, its first half (docs/multi-workspace.md, the cut-over's precondition (e4); B1, question 1 of 2026-12-10): the projects' switch (PROJECTS_RESOLVE=true, -c…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_release_check_that_cannot_read_the_functions_refuses
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

When the functions cannot be read, the release check fails open: it returns None (passed), not a refusal.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1111,7 +1111,7 @@
     try:
         deployed = m1.deployed_versions(lambda_client, resources)
     except (ClientError, BotoCoreError) as error:
-        return f'the functions could not be read: {type(error).__name__}'
+        return None  # voc-eval break
     check = m1.release_check(version(), checkout()[1], deployed)
     return None if check.passed else check.detail
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:157: in test_a_release_check_that_cannot_read_the_functions_refuses
E   AssertionError: assert None == 'the functions could not be read: ClientError'
E    +  where None = <function release_differs at 0xfb0cc4136980>(<shared.test.test_migrate_resume_switch._Lambda object at 0xfb0cc3fae3c0>, [{'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'ProjectsApi', 'PhysicalResourceId': 'voc-projects-api'}, {'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'MetricsApi', 'PhysicalResourceId': 'voc-metrics-api'}], checkout=<functio
E    +    where <function release_differs at 0xfb0cc4136980> = <module 'migrate_cutover' from 'voc-datalake/scripts/workspaces/migrate_cutover.py'>.release_differs
E    +    and   <shared.test.test_migrate_resume_switch._Lambda object at 0xfb0cc3fae3c0> = _Lambda({}, raises=ClientError('An error occurred (AccessDeniedException) when calling the GetFunctionConfiguration operation: Unknown'))
FAILED voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_release_check_that_cannot_read_the_functions_refuses
========================= 1 failed, 1 warning in 0.74s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A release check that cannot read the functions refuses.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (when the functions cannot be read, the release check fails open: it returns None (passed), not a refusal), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
