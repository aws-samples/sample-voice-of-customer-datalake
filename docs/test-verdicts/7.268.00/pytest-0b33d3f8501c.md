---
item: 7.268.00
test: voc-datalake/lambda/shared/test/test_mcp_credential_pin_stale_claim.py::test_a_stale_claim_naming_another_workspace_is_the_pins_one_404_not_pin_elsewhere
digest: 9616013f591b255d0366d7cb115278b1f3c5c161a830e5c4a9c1b9dc7bada2c9
verdict: ACCEPT
evaluator: voc-eval/186
author: voc-mp-d/author
sha: e6235f5dd
tree: 97cf2d1154b6641e3d4121f4e38fa6afabfbc1f3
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
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_credential_pin_stale_claim.py F [100%]
voc-datalake/lambda/shared/test/test_mcp_credential_pin_stale_claim.py:36: in test_a_stale_claim_naming_another_workspace_is_the_pins_one_404_not_pin_elsewhere
E   AssertionError: assert ('Project not found', None) == ('Project not...in_not_found')
E     
E     At index 1 diff: None != 'pin_not_found'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_mcp_credential_pin_stale_claim.py::test_a_stale_claim_naming_another_workspace_is_the_pins_one_404_not_pin_elsewhere
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `mcp_workspace_pin.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_credential_pin_stale_claim.py . [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_credential_pin_stale_claim.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_credential_pin_stale_claim.py . [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A stale claim naming another workspace is the pins one 404 not pin elsewhere.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (the pin's 404 carries no `pin_not_found` code), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/186 on voc-lead's carry of 3h-S9's review follow-ups (fd73d16b9 + 73c79ce87) as 7.271.00 (tree 97cf2d11, at e6235f5dd), the first record of this test: the Break, Red and Green above are this run's.
