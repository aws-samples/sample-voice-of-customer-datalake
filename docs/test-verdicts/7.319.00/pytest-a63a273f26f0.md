---
item: 7.319.00
test: voc-datalake/lambda/api/test/test_email_inbox_workspace.py::test_a_save_with_the_address_off_releases_a_claim_this_workspace_left_behind
digest: 5570fea8380cd6eb2825d96c44dd61e70113f52f555e2c25d0fed74d095dae54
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_email_inbox_workspace.py::test_a_save_with_the_address_off_releases_a_claim_this_workspace_left_behind
```

Every run below is this command, run from the root of a scratch tree checked out at 7659a4429 (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A save with the address off releases the claim only when it names `address_enabled` itself. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2638,2 +2638,2 @@
-        if scope.context and scope.context.slug and scope.workspace:
-            release_inbox(_configured_table(), scope.context.slug, scope.workspace)
+        if inbox.ADDRESS_ENABLED in body and scope.context and scope.context.slug and scope.workspace:
+            release_inbox(_configured_table(), scope.context.slug, scope.workspace)
```


## Red

```
_ test_a_save_with_the_address_off_releases_a_claim_this_workspace_left_behind _
<scratch>/voc-datalake/lambda/api/test/test_email_inbox_workspace.py:139: in test_a_save_with_the_address_off_releases_a_claim_this_workspace_left_behind
    assert _claim('acme') is None
E   AssertionError: assert {'pk': 'EMAIL_INBOX#acme', 'sk': 'META', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'} is None
E    +  where {'pk': 'EMAIL_INBOX#acme', 'sk': 'META', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'} = _claim('acme')
FAILED <scratch>/voc-datalake/lambda/api/test/test_email_inbox_workspace.py::test_a_save_with_the_address_off_releases_a_claim_this_workspace_left_behind
============================== 1 failed in 0.82s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_email_inbox_workspace.py::test_a_save_with_the_address_off_releases_a_claim_this_workspace_left_behind
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

## Reasons

- **tests_item**: a claim the workspace left behind (its row off) is released by its next save that leaves the address off.
- **real_path**: the settings Lambda's own routes through its Powertools app (the cross-workspace settings world: workspaces A and B in moto, the aggregates and workspaces tables), with the handler's own scope, gate, claim and release (`shared/workspace_routing.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, codes, keys, claims and caps are the test's literals or rows read back
  from moto, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree f9877e61 at c92ac348a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
