---
item: 7.294.00
test: voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_projects_switch_is_the_servers
digest: 9baafed908f7a74f1399334c4780f5e2902ce8cc5fb74660ca59ef55d703d482
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: b9d92a780
tree: 045d780aac5427655dd56c08b290cf6c5fd4979c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-S12a-1, the projects' switch: `-c workspacesNative=true` sets `PROJECTS_RESOLVE=true` on every Lambda, which `project_request_scope.RESOLVE` reads once at start (exactly `true`; anything else, absent included, is off); with it on a project route not per workspace yet answers a 409 `not_per_workspace_yet` naming its slice (only `/projects/library` and below, and the reviewer routes, resolve their own scope); the other shared stores (people, a Promote, the automations) stay refused in any workspace, default too, until they are split; `projects_shared` tells the web app whether a workspace still shares the projects; the stream reads the same switch.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_projects_switch_is_the_servers
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 2c21dbb4c, the carry's base.

## Break

The stream reads the switch's value as `1`, not the server's `true`.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts b/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
--- a/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
+++ b/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
@@ -25,7 +25,7 @@
 /** Whether the projects are split into workspaces (3h-S12a-1): the deployment's switch, read once at start as
  *  lambda/shared/project_request_scope.py `RESOLVE` reads it (LOCKSTEP). With it on, a project's create is no shared
  *  write, and default shares the other stores too (its projects are its own then). */
-export const PROJECTS_RESOLVED = process.env['PROJECTS_RESOLVE'] === 'true';
+export const PROJECTS_RESOLVED = process.env['PROJECTS_RESOLVE'] === '1';
 
 /** LOCKSTEP with lambda/shared/workspace_ids.py `DEFAULT_WORKSPACE_SLUG`. */
 const DEFAULT_WORKSPACE_SLUG = 'default';
```

## Red

```
___________________ test_its_projects_switch_is_the_servers ____________________
<scratch>/voc-datalake/lambda/api/test/test_plan_step_shared_rule.py:60: in test_its_projects_switch_is_the_servers
    assert _ts_constant(PLAN_STEP_RULE.read_text('utf-8'), 'PROJECTS_RESOLVED') == expected
E   assert "process.env[...LVE'] === '1'" == "process.env[...'] === 'true'"
E     
E     - process.env['PROJECTS_RESOLVE'] === 'true'
E     ?                                      ^^^^
E     + process.env['PROJECTS_RESOLVE'] === '1'
E     ?                                      ^
FAILED <scratch>/voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_projects_switch_is_the_servers
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_projects_switch_is_the_servers
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

## Reasons

- **Tests the item.** Its projects switch is the servers.
- **Real path.** The real projects and workspaces handlers (`lambda_handler` and the suites' `call`), the request scope (`shared/project_request_scope.py`) and the stream's rule file as the repository holds it, over the suites' moto worlds; nothing of the rule under test mocked (the switch itself patched as the suites do).
- **Not a tautology.** The expected statuses, codes, sentences and flags are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (the stream reads the switch's value as `1`, not the server's `true`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.294.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 045d780a at b9d92a780 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at b9d92a780 as 7.294.00, taken for voc-eval/248 (voc-lead's 12:11, which gave voc-eval2 7.574.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
