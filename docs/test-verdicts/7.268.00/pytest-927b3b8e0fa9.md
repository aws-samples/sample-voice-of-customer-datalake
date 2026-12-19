---
item: 7.268.00
test: voc-datalake/lambda/shared/test/test_mcp_credential_pin.py::test_a_pin_of_another_workspace_the_maker_can_view_there_is_refused_by_name
digest: 72017b973af613ec402c554b453c42c4306072e6da43eece6eabf686ff46eb2e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_mcp_credential_pin.py::test_a_pin_of_another_workspace_the_maker_can_view_there_is_refused_by_name
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e9a8a54db, the carry's base.

## Break

A pin of a project that lives elsewhere is never refused by name (always the 404).

```diff
diff --git a/voc-datalake/lambda/shared/mcp_workspace_pin.py b/voc-datalake/lambda/shared/mcp_workspace_pin.py
--- a/voc-datalake/lambda/shared/mcp_workspace_pin.py
+++ b/voc-datalake/lambda/shared/mcp_workspace_pin.py
@@ -94,7 +94,7 @@
                                                  membership=membership_of(context))
     except NotFoundError:
         # Only a project id reaches here (a malformed one was refused before any read).
-        if _viewable_where_it_lives(table, str(project_id), caller, context):
+        if False:
             raise ValidationError(PIN_ELSEWHERE, code=PIN_ELSEWHERE_CODE) from None
         raise
 
```

## Red

```
_ test_a_pin_of_another_workspace_the_maker_can_view_there_is_refused_by_name __
<scratch>/voc-datalake/lambda/shared/test/test_mcp_credential_pin.py:148: in test_a_pin_of_another_workspace_the_maker_can_view_there_is_refused_by_name
    assert refusal == (ValidationError, pin.PIN_ELSEWHERE)
E   AssertionError: assert (<class 'shar...ct not found') == (<class 'shar...is workspace')
E     
E     At index 0 diff: <class 'shared.exceptions.NotFoundError'> != <class 'shared.exceptions.ValidationError'>
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_mcp_credential_pin.py::test_a_pin_of_another_workspace_the_maker_can_view_there_is_refused_by_name
============================== 1 failed in 1.65s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_mcp_credential_pin.py::test_a_pin_of_another_workspace_the_maker_can_view_there_is_refused_by_name
============================== 1 passed in 1.63s ===============================
```

```
============================== 1 passed in 1.61s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

## Reasons

- **Tests the item.** A pin of another workspace the maker can view there is refused by name.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (a pin of a project that lives elsewhere is never refused by name (always the 404)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/182 on voc-lead's carry of 3h-S9 (c969adb98 + 07107b78f) as 7.268.00 (tree 468f3c61, at e9a8a54db), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.268.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
