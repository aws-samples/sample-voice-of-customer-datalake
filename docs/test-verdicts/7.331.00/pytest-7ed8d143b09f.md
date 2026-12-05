---
item: 7.331.00
test: voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_the_deployments_channel_is_never_a_workspaces_address
digest: bc2db8dc7405f17d77053bafcc336810cfa4ed5fd63333b8baf707177c98ffbe
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: c92ac348a
tree: f9877e613d9b0839a347874122bdcdf655a64535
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_the_deployments_channel_is_never_a_workspaces_address
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The deployment's channel is taken from every recipient alias, the workspaces' addresses included. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/intake.py
+++ b/voc-datalake/lambda/email_intake/intake.py
@@ -342,2 +342,2 @@
-    aliases = ([ctx.inbox_local] if ctx.routed is not None else
-               [a for a in mime.recipient_aliases(parsed.message, ctx.inbox_domain) if a not in ctx.workspace_locals])
+    aliases = ([ctx.inbox_local] if ctx.routed is not None else
+               mime.recipient_aliases(parsed.message, ctx.inbox_domain))
```

## Red

```
__________ test_the_deployments_channel_is_never_a_workspaces_address __________
<scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py:256: in test_the_deployments_channel_is_never_a_workspaces_address
    assert channels == {'': 'someone', WS_A: 'acme'}
E   AssertionError: assert {'': 'acme', ...C7D8': 'acme'} == {'': 'someone...C7D8': 'acme'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'': 'acme'} != {'': 'someone'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_the_deployments_channel_is_never_a_workspaces_address
============================== 1 failed in 0.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_the_deployments_channel_is_never_a_workspaces_address
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

## Reasons

- **tests_item**: the deployment's channel is the alias it was sent to, never a workspace's address beside it.
- **real_path**: the worker's own `process_email` path (`email_intake/intake.py`, `state.py`, `raw_keep.py`) over moto's voc-watermarks, voc-aggregates, voc-workspaces, S3 and the queue, with the real claim read (`shared/workspace_routing.route_inbox`) and the workspace layer (`ws_table`). Only the model call is faked (the edge).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, stamps, channels, keys and counters are the test's literals or rows read
  back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/email_intake/test/` under the testpaths, with no skip mark.
