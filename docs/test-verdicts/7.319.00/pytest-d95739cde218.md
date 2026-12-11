---
item: 7.319.00
test: voc-datalake/lambda/api/test/test_email_inbox_workspace.py::test_a_caps_save_keeps_off_an_address_whose_row_says_on_without_its_claim
digest: 8a98cbd073b7d8a2baf77c3ae58d6e8a142ff2623e7b20d59da0e67b84f49ef3
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-lead-3h/b4wland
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

The email inbox's settings per workspace (E1), behind the projects seam.
- Its three routes (`INBOX_ROUTES`: `GET`/`PUT /settings/email-inbox`, `POST .../feedback-type-dimension`) take their
  scope from the projects seam and act in the request's workspace for its own admins, the role read fresh: the
  workspace's own caps and counters, its own PII policy and dimensions, and the defaults when it has no row.
- One address per workspace, `{slug}@<domain>`: `address_enabled: true` claims `EMAIL_INBOX#{slug}` / `META` in
  voc-aggregates (`claim_inbox`, a conditional put of a new key naming the workspace and nothing else); the settings
  API writes nothing in voc-workspaces. A 409 refuses an address that is taken, reserved (the deployment's aliases and
  the system local parts) or not deployed, before anything is written. The claim is released when the row cannot be
  written, only if that save wrote it (an address already on keeps its claim); every save that leaves the address off
  releases any claim of the workspace's, and only its own (`release_inbox`, conditional on the claim naming it).
- The address is on only while the row says on and the claim names the workspace (`_address_on`, through
  `claimed_by`): the settings read it so, and a save that leaves `address_enabled` out keeps it as the page
  shows it (a row saying on without its claim stays off and is never claimed again).
- The workspace hard delete sweeps the inbox's caps and counters with its settings; the claim stays, as the slug
  guard does, and the completed delete's record says so (`KEPT`'s `inbox_claim`).
- With the seam off (`RESOLVE` off, as in production until the flip) the three routes are the deployment's, as
  before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_email_inbox_workspace.py::test_a_caps_save_keeps_off_an_address_whose_row_says_on_without_its_claim
```

Every run below is this command, run from the root of a scratch tree checked out at 7659a4429 (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A save that leaves `address_enabled` out takes it from the row's flag alone (the rule before the fix).

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2639,8 +2639,7 @@
     key = inbox.workspace_config_key(ws)
     slug = scope.context.slug if scope.context else ''
     # (left out, it stays as the page shows it: a row saying on without its claim is off, never claimed again)
-    wanted = _wanted_address(body, inbox.ADDRESS_ENABLED not in body
-                             and _address_on(_configured_table(), _settings_row(key), slug, ws))
+    wanted = _wanted_address(body, _settings_row(key).get(inbox.ADDRESS_ENABLED) is True)
     item = {**key, **caps, inbox.ADDRESS_ENABLED: wanted, 'updated_at': now_iso(), 'updated_by': by}
     if not wanted:
         _configured_table().put_item(Item=item)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_a_caps_save_keeps_off_an_address_whose_row_says_on_without_its_claim ___
voc-datalake/lambda/api/test/test_email_inbox_workspace.py:198: in test_a_caps_save_keeps_off_an_address_whose_row_says_on_without_its_claim
    assert (body['address_enabled'], body['addresses']) == (False, [])
E   AssertionError: assert (True, ['acme...example.com']) == (False, [])
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"put_email_inbox_route:2632","message":"Email inbox caps saved","timestamp":"2026-12-11 12:00:00,707+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260957069106480'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='260957069106816'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260957069107152'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260957069107488'>","daily_cap":50,"sender_daily_cap":5,"daily_model_calls":100,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,714+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260957069106480'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260957069107152'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260957069107488'>","cpu_ms":14.5,"wall_ms":14.5,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400714,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260957069106480'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:settings_handler.py:2632 Email inbox caps saved
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_email_inbox_workspace.py::test_a_caps_save_keeps_off_an_address_whose_row_says_on_without_its_claim
============================== 1 failed in 0.82s ===============================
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

voc-datalake/lambda/api/test/test_email_inbox_workspace.py .             [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_email_inbox_workspace.py .             [100%]

============================== 1 passed in 0.80s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_email_inbox_workspace.py .             [100%]

============================== 1 passed in 0.78s ===============================
```

## Reasons

- **tests_item**: with A's row saying on and no claim, a caps save that leaves `address_enabled` out answers off with no address, makes no claim, and writes the row off.
- **real_path**: the settings Lambda's own routes through its Powertools app (the cross-workspace settings world: workspaces A and B in moto, the aggregates and workspaces tables), with the handler's own scope, gate, claim and release (`shared/workspace_routing.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, codes, keys, claims and caps are the test's literals or rows read back
  from moto, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree f9877e61 at c92ac348a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/242 on voc-lead's train 13 (at 93eddc019) as 7.319.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.319.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree ef03e128), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
