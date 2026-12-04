---
item: 7.268.00
test: voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py::test_a_sign_in_approved_in_a_workspace_checks_its_pin_there
digest: 5f5ecaa6af8fb50a6720f86a912902a4fe694a45941e01f7b3a81abb45343168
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py::test_a_sign_in_approved_in_a_workspace_checks_its_pin_there
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e9a8a54db, the carry's base.

## Break

A sign-in's pin is checked as if approved outside any workspace.

```diff
diff --git a/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py b/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
--- a/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
+++ b/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
@@ -137,7 +137,7 @@
         raise ValidationError(refused.description) from refused
     scope = _consented_scope(body, request)
     # The pin is checked in the workspace the sign-in is approved in (shared/mcp_workspace_pin.py ``require_pin``).
-    project_id = require_pin(_projects(), body.get('project_id'), caller, context, public_error=FAILED_CONSENT)
+    project_id = require_pin(_projects(), body.get('project_id'), caller, None, public_error=FAILED_CONSENT)
     now = _now()
     store.put_grant(_projects(), grants.grant_item(
         subject=caller.subject, username=caller.username, is_admin=caller.is_admin, client_id=request.client_id,
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py F         [100%]
voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py:119: in test_a_sign_in_approved_in_a_workspace_checks_its_pin_there
E   AssertionError: assert [{'pk': 'MCPG..._grant', ...}] == []
E     
E     Left contains one more item: {'pk': 'MCPGTOKEN', 'sk': 'TOKEN#oag_0402ae7056df71813aa9b4327821a3f399e9bf5c', 'token_id': 'oag_0402ae7056df71813aa9b4327821a3f399e9bf5c', 'kind': 'oauth_grant', ...}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py::test_a_sign_in_approved_in_a_workspace_checks_its_pin_there
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `mcp_oauth_consent_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py .         [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py .         [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py .         [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A sign in approved in a workspace checks its pin there.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (a sign-in's pin is checked as if approved outside any workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/182 on voc-lead's carry of 3h-S9 (c969adb98 + 07107b78f) as 7.268.00 (tree 468f3c61, at e9a8a54db), the first record of this test: the Break, Red and Green above are this run's.
