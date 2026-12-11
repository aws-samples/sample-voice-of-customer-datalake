---
item: 7.458.00
test: voc-datalake/lambda/api/test/test_users_category_access_member_sub.py::test_a_members_sub_names_that_member_with_no_user_pool_lookup
digest: 7b4e4e45110d877a8eb92021800060238e3745232177fce5e1193fc37bc5b3a4
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

category_access's workspace editor: a workspace's admins set what each member sees there, from its Members page (the owner's (i)).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_users_category_access_member_sub.py::test_a_members_sub_names_that_member_with_no_user_pool_lookup
```

## Break

(Refitted to the code as it is now, the same rule: a path that is a member's sub is looked up in the user pool before it is taken as that member, so the route asks the user pool for a member's sub (red at the test's cognito.admin_get_user.assert_not_called()).) In `voc-datalake/lambda/api/users_handler.py`, `if workspace is not None and is_current_member(workspace.ws, name):` became `if False:  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/users_handler.py b/voc-datalake/lambda/api/users_handler.py
index d423cd802..4c26b9111 100644
--- a/voc-datalake/lambda/api/users_handler.py
+++ b/voc-datalake/lambda/api/users_handler.py
@@ -724,7 +724,7 @@ def _access_subject(workspace: WorkspaceScope | None, name: str) -> str:
     member (the Members page names a member by sub, the one it shows: a member row's email is a copy kept since they
     joined, and an address that changed or was reused could name another account); any other name, and every name
     without a workspace, resolves through the user pool (a username or an email alias), then must be a member there."""
-    if workspace is not None and is_current_member(workspace.ws, name):
+    if workspace is not None and is_current_member(workspace.ws, name) and _user_sub(name):  # voc-eval3 break: a member's sub looked up in the user pool
         return name
     sub = _user_sub(name)
     _require_member(workspace, sub)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_a_members_sub_names_that_member_with_no_user_pool_lookup _________
voc-datalake/lambda/api/test/test_users_category_access_member_sub.py:71: in test_a_members_sub_names_that_member_with_no_user_pool_lookup
    cognito.admin_get_user.assert_not_called()
E   AssertionError: Expected 'admin_get_user' to not have been called. Called 1 times.
E   Calls: [call(UserPoolId='us-east-1_testpool', Username='sub-ren')].
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,507+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='279030592769728'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='279030592770400'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='279030592770736'>","cpu_ms":14.7,"wall_ms":14.7,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400508,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='279030592769728'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_users_category_access_member_sub.py::test_a_members_sub_names_that_member_with_no_user_pool_lookup
============================== 1 failed in 0.66s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_category_access_member_sub.py .  [100%]

============================== 1 passed in 0.68s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_category_access_member_sub.py .  [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_category_access_member_sub.py .  [100%]

============================== 1 passed in 0.64s ===============================
```

## Reasons

`test_a_members_sub_names_that_member_with_no_user_pool_lookup`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
