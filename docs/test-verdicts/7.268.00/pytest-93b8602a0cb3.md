---
item: 7.268.00
test: voc-datalake/lambda/shared/test/test_mcp_credential_pin.py::test_the_outcomes_the_mock_copies_are_require_pins[deployment]
digest: 72017b973af613ec402c554b453c42c4306072e6da43eece6eabf686ff46eb2e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: e25cf6149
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_mcp_credential_pin.py::test_the_outcomes_the_mock_copies_are_require_pins[deployment]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e9a8a54db, the carry's base.

## Break

The named refusal carries no `pin_elsewhere` code.

```diff
diff --git a/voc-datalake/lambda/shared/mcp_workspace_pin.py b/voc-datalake/lambda/shared/mcp_workspace_pin.py
--- a/voc-datalake/lambda/shared/mcp_workspace_pin.py
+++ b/voc-datalake/lambda/shared/mcp_workspace_pin.py
@@ -95,7 +95,7 @@
     except NotFoundError:
         # Only a project id reaches here (a malformed one was refused before any read).
         if _viewable_where_it_lives(table, str(project_id), caller, context):
-            raise ValidationError(PIN_ELSEWHERE, code=PIN_ELSEWHERE_CODE) from None
+            raise ValidationError(PIN_ELSEWHERE) from None
         raise
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_credential_pin.py F             [100%]
voc-datalake/lambda/shared/test/test_mcp_credential_pin.py:276: in test_the_outcomes_the_mock_copies_are_require_pins
E   AssertionError: assert (400, None, '...is workspace') == (400, 'pin_el...is workspace')
E     
E     At index 1 diff: None != 'pin_elsewhere'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_mcp_credential_pin.py::test_the_outcomes_the_mock_copies_are_require_pins[deployment]
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `mcp_workspace_pin.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_credential_pin.py .             [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_credential_pin.py .             [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_credential_pin.py .             [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

## Reasons

- **Tests the item.** The outcomes the mock copies are require pins.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (the named refusal carries no `pin_elsewhere` code), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/182 on voc-lead's carry of 3h-S9 (c969adb98 + 07107b78f) as 7.268.00 (tree 468f3c61, at e9a8a54db), the first record of this test: the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.268.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
