---
item: 7.268.00
test: voc-datalake/lambda/shared/test/test_mcp_credential_pin.py::test_a_pin_of_another_workspace_the_maker_is_not_a_member_of_is_a_missing_project
digest: 30db31ff5976f4e3ada0e6647f6ec1e2136649235413c01e5a588c0a6368d217
verdict: ACCEPT
evaluator: voc-eval/182
author: voc-mp-d/author
sha: e9a8a54db
tree: 468f3c614cf8de25b1dfaae4a31a1420768a5867
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An MCP credential made inside a workspace pins only a project of that workspace its maker can view, checked there with the resolved membership, once the projects flip takes effect (before it, in the deployment as before); a project that lives elsewhere is refused by name (`pin_elsewhere`) only for someone who can view it where it lives, otherwise the pin's one 404 (`pin_not_found`); a failed read is the route's own error; a workspace credential acts only while its workspace is active, the status read once per warm container and a failed read never a pass.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_mcp_credential_pin.py::test_a_pin_of_another_workspace_the_maker_is_not_a_member_of_is_a_missing_project
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e9a8a54db, the carry's base.

## Break

Someone who is not a member of the project's workspace is still told it lives elsewhere.

```diff
diff --git a/voc-datalake/lambda/shared/mcp_workspace_pin.py b/voc-datalake/lambda/shared/mcp_workspace_pin.py
--- a/voc-datalake/lambda/shared/mcp_workspace_pin.py
+++ b/voc-datalake/lambda/shared/mcp_workspace_pin.py
@@ -115,7 +115,7 @@
             return True
         there = current_context(lives.ws, caller.subject)
         if there is None:
-            return False
+            return True
         project_gate.require_viewable_pin(table, project_id, caller, workspace=lives, membership=membership_of(there))
     except (NotFoundError, AuthorizationError):
         return False
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_credential_pin.py F             [100%]
voc-datalake/lambda/shared/test/test_mcp_credential_pin.py:156: in test_a_pin_of_another_workspace_the_maker_is_not_a_member_of_is_a_missing_project
E   AssertionError: assert (<class 'shar...is workspace') == (<class 'shar...ct not found')
E     
E     At index 0 diff: <class 'shared.exceptions.ValidationError'> != <class 'shared.exceptions.NotFoundError'>
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_mcp_credential_pin.py::test_a_pin_of_another_workspace_the_maker_is_not_a_member_of_is_a_missing_project
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `mcp_workspace_pin.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_credential_pin.py .             [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_credential_pin.py .             [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_credential_pin.py .             [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A pin of another workspace the maker is not a member of is a missing project.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (someone who is not a member of the project's workspace is still told it lives elsewhere), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/182 on voc-lead's carry of 3h-S9 (c969adb98 + 07107b78f) as 7.268.00 (tree 468f3c61, at e9a8a54db), the first record of this test: the Break, Red and Green above are this run's.
