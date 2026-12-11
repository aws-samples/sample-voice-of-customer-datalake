---
item: 7.268.00
test: voc-datalake/lambda/shared/test/test_mcp_credential_pin_stale_claim.py::test_a_stale_claim_naming_another_workspace_is_the_pins_one_404_not_pin_elsewhere
digest: 02ce88f819abe9a02a6acd62202b8d6662f80d714c772d66349cda68cd96743e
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

An MCP credential made inside a workspace pins only a project of that workspace its maker can view, checked there with the resolved membership, once the projects flip takes effect (before it, in the deployment as before); a project that lives elsewhere is refused by name (`pin_elsewhere`) only for someone who can view it where it lives, otherwise the pin's one 404 (`pin_not_found`); a failed read is the route's own error; a workspace credential acts only while its workspace is active, the status read once per warm container and a failed read never a pass.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_mcp_credential_pin_stale_claim.py::test_a_stale_claim_naming_another_workspace_is_the_pins_one_404_not_pin_elsewhere
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e6235f5dd, the carry's base.

## Break

The pin's 404 carries no `pin_not_found` code.

```diff
diff --git a/voc-datalake/lambda/shared/mcp_workspace_pin.py b/voc-datalake/lambda/shared/mcp_workspace_pin.py
--- a/voc-datalake/lambda/shared/mcp_workspace_pin.py
+++ b/voc-datalake/lambda/shared/mcp_workspace_pin.py
@@ -73,7 +73,7 @@
     try:
         return _require_pin(table, project_id, caller, context)
     except NotFoundError as exc:
-        raise NotFoundError(str(exc), code=PIN_NOT_FOUND_CODE) from None
+        raise
     except (ClientError, BotoCoreError) as exc:
         logger.exception('Error checking the credential pin')  # the AWS error stays in the log, never in the answer
         raise ServiceError(public_error) from exc
```

## Red

```
_ test_a_stale_claim_naming_another_workspace_is_the_pins_one_404_not_pin_elsewhere _
<scratch>/voc-datalake/lambda/shared/test/test_mcp_credential_pin_stale_claim.py:36: in test_a_stale_claim_naming_another_workspace_is_the_pins_one_404_not_pin_elsewhere
    assert (str(raised.value), raised.value.code) == ('Project not found', pin.PIN_NOT_FOUND_CODE)
E   AssertionError: assert ('Project not found', None) == ('Project not...in_not_found')
E     
E     At index 1 diff: None != 'pin_not_found'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_mcp_credential_pin_stale_claim.py::test_a_stale_claim_naming_another_workspace_is_the_pins_one_404_not_pin_elsewhere
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_mcp_credential_pin_stale_claim.py::test_a_stale_claim_naming_another_workspace_is_the_pins_one_404_not_pin_elsewhere
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

## Reasons

- **Tests the item.** A stale claim naming another workspace is the pins one 404 not pin elsewhere.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (the pin's 404 carries no `pin_not_found` code), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/186 on voc-lead's carry of 3h-S9's review follow-ups (fd73d16b9 + 73c79ce87) as 7.271.00 (tree 97cf2d11, at e6235f5dd), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.268.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
