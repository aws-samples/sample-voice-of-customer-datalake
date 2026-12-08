---
item: 7.319.00
test: voc-datalake/lambda/api/test/test_email_inbox_workspace.py::test_a_save_with_the_address_off_leaves_another_workspaces_claim
digest: 9a139ffeccbb7e1bd3e482650add47850b95981b16d533e7948cbc08dd8cf33f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_email_inbox_workspace.py::test_a_save_with_the_address_off_leaves_another_workspaces_claim
```

Every run below is this command, run from the root of a scratch tree checked out at 7659a4429 (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The release deletes the claim whoever it names.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_routing.py b/voc-datalake/lambda/shared/workspace_routing.py
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -226,9 +226,7 @@
     """Release ``scope``'s claim of ``local``: only one that names ``scope`` (another workspace's, or none, is left as
     it is, silently)."""
     try:
-        aggregates.delete_item(Key=inbox_claim_key(local), ConditionExpression='#ws = :ws',
-                               ExpressionAttributeNames={'#ws': WORKSPACE_FIELD},
-                               ExpressionAttributeValues={':ws': scope.ws})
+        aggregates.delete_item(Key=inbox_claim_key(local))
     except ClientError as error:
         if not is_conditional_check_failure(error):
             raise
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_email_inbox_workspace.py F             [100%]
voc-datalake/lambda/api/test/test_email_inbox_workspace.py:146: in test_a_save_with_the_address_off_leaves_another_workspaces_claim
E   AssertionError: assert None == 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
E    +  where None = <built-in method get of dict object at 0xfb0877a26180>('workspace_id')
E    +    where <built-in method get of dict object at 0xfb0877a26180> = (None or {}).get
E    +      where None = _claim('acme')
FAILED voc-datalake/lambda/api/test/test_email_inbox_workspace.py::test_a_save_with_the_address_off_leaves_another_workspaces_claim
========================= 1 failed, 1 warning in 1.12s =========================
```

## Green

After `workspace_routing.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_email_inbox_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_email_inbox_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.95s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_email_inbox_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a save of A's caps with its address off leaves B's claim of `acme` as it was, naming B.
- **real_path**: the settings Lambda's own routes through its Powertools app (the cross-workspace settings world: workspaces A and B in moto, the aggregates and workspaces tables), with the handler's own scope, gate, claim and release (`shared/workspace_routing.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, codes, keys, claims and caps are the test's literals or rows read back
  from moto, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree f9877e61 at c92ac348a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/242 on voc-lead's train 13 (at 93eddc019) as 7.319.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.319.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
