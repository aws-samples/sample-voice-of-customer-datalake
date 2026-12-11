---
item: 7.331.00
test: voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_deferral_is_counted_on_its_own_counters
digest: c19715434baea7cd2ff9b97030f93a3fa1f5c9b9bbbd116bf609944c0955128e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 6e6183324
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The email intake worker routes an email to the workspace whose inbox claims its address (E2), on E1's claim.
- A recipient local part at the inbound domain that a workspace claims (`EMAIL_INBOX#{local}` / `META` in
  voc-aggregates, E1; read by `route_inbox`: `claimed_by`, then the workspace's META status in voc-workspaces) is that
  workspace's while the workspace is active and its settings row reads `address_enabled` (both, never one alone). The
  deployment's aliases (never routed, even if claimed) and a local part no workspace claims are the deployment's, as
  before. An address that is off, or a workspace not active, decides nothing and never sends the email to the
  deployment. At most 5 workspaces an email, each decided on its own state.
- Every target is decided before a deferral or error is raised; each deferring target counts its own deferral, and a
  target already decided is never decided twice when the email comes back.
- A workspace's own rows go through `ws_table`: its dedupe rows (each listed first in `WS#{ws}#WATERMARK_KEYS` for its
  hard delete), caps, counters and model budget; its own source profile; its raw copy under
  `ws/{ws}/raw/email_intake/`; its message queued stamped through `workspace_payload`.
- Without voc-workspaces (`WORKSPACES_TABLE` unset) every email is the deployment's.
- The worker reads nothing of voc-workspaces but a claiming workspace's status. The settings' `_address_on` is off
  while the inbox is not deployed (E1's commit review).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_deferral_is_counted_on_its_own_counters
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A deferral is counted on the deployment's counters whatever target deferred. (Refitted at train 47's (A), 688a5a0a4: A workspace's deferral is counted on its own counters and also on the deployment's.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/handler.py
+++ b/voc-datalake/lambda/email_intake/handler.py
@@ -153,1 +153,1 @@
-    for state in error.states or (ctx.state,):
+    for state in ((*error.states, ctx.state) if error.states else (ctx.state,)):
```

## Red

```
__________ test_a_workspaces_deferral_is_counted_on_its_own_counters ___________
<scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py:189: in test_a_workspaces_deferral_is_counted_on_its_own_counters
    assert 'Item' not in aws['aggregates'].get_item(Key=inbox.stats_key(DAY))
E   AssertionError: assert 'Item' not in {'Item': {'pk': 'EMAIL_INTAKE#stats', 'sk': '2026-03-02', 'deferred': Decimal('1'), 'ttl': Decimal('1804766400')}, 'Re...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}
E    +  where {'Item': {'pk': 'EMAIL_INTAKE#stats', 'sk': '2026-03-02', 'deferred': Decimal('1'), 'ttl': Decimal('1804766400')}, 'Re...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'EMAIL_INTAKE#stats', 'sk': '2026-03-02'})
E    +    where get_item = dynamodb.Table(name='test-aggregates').get_item
E    +    and   {'pk': 'EMAIL_INTAKE#stats', 'sk': '2026-03-02'} = <function stats_key at 0xee9383420b40>('2026-03-02')
E    +      where <function stats_key at 0xee9383420b40> = inbox.stats_key
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_deferral_is_counted_on_its_own_counters
============================== 1 failed in 0.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_deferral_is_counted_on_its_own_counters
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

## Reasons

- **tests_item**: a workspace's deferral counts on its own counters, not the deployment's.
- **real_path**: the worker's own `process_email` path (`email_intake/intake.py`, `state.py`, `raw_keep.py`) over moto's voc-watermarks, voc-aggregates, voc-workspaces, S3 and the queue, with the real claim read (`shared/workspace_routing.route_inbox`) and the workspace layer (`ws_table`). Only the model call is faked (the edge).
- **fails_on_break**: with the break above, the test is red at its own check (Red: A's counters row has no `deferred` (a KeyError inside the test's own assertion)).
- **not_tautology**: the expected statuses, stamps, channels, keys and counters are the test's literals or rows read
  back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/email_intake/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 789524e2 at 6e6183324 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
