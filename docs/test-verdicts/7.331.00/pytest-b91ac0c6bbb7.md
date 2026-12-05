---
item: 7.331.00
test: voc-datalake/lambda/shared/test/test_inbox_routing.py::test_a_claim_that_routes_nowhere_is_unroutable[not-a-workspace-id]
digest: 4b20dd05161792ebda176e9aa3b85dccbbb64e0e7ba488bf73cfe67ae14b58ba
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_inbox_routing.py::test_a_claim_that_routes_nowhere_is_unroutable[not-a-workspace-id]'
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A claim naming no workspace id is looked up as one. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -203,3 +203,1 @@
-    if not is_workspace_id(ws):
-        raise Unroutable
-    return _routed(workspaces, ws)
+    return _routed(workspaces, ws)
```

## Red

```
______ test_a_claim_that_routes_nowhere_is_unroutable[not-a-workspace-id] ______
<scratch>/voc-datalake/lambda/shared/test/test_inbox_routing.py:43: in test_a_claim_that_routes_nowhere_is_unroutable
    route_inbox(aggregates, 'acme', _table(meta))
<scratch>/voc-datalake/lambda/shared/workspace_routing.py:203: in route_inbox
    return _routed(workspaces, ws)
           ^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/workspace_routing.py:101: in _routed
    meta = consistent_item(table, {'pk': ws_key(ws), 'sk': LOOKUP_SORT_KEY}, STATUS_READ_ATTRIBUTES)
                                         ^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/workspace_ids.py:93: in ws_key
    raise ValueError('not a workspace id')
E   ValueError: not a workspace id
FAILED <scratch>/voc-datalake/lambda/shared/test/test_inbox_routing.py::test_a_claim_that_routes_nowhere_is_unroutable[not-a-workspace-id]
============================== 1 failed in 0.40s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_inbox_routing.py::test_a_claim_that_routes_nowhere_is_unroutable[not-a-workspace-id]
============================== 1 passed in 0.37s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

## Reasons

- **tests_item**: a claim whose `workspace_id` is not a workspace id is `Unroutable` (decided for no one).
- **real_path**: `shared/workspace_routing.py`'s own `route_inbox` (with its `claimed_by` and `_routed`), on two table stand-ins whose `get_item` answers the rows given, so its own keys, reads and refusals run.
- **fails_on_break**: with the break above, the test is red at its own check (Red: `pytest.raises(Unroutable)` sees another error, or none).
- **not_tautology**: the expected keys, ids and answers are the test's literals and the stand-ins' calls, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (stand-ins, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
