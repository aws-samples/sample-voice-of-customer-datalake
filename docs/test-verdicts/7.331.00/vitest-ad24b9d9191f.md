---
item: 7.331.00
test: voc-datalake/lib/stacks/email-intake-workspaces.test.ts::email inbox: a workspace's mail (E2) > reads nothing of voc-workspaces but a workspace's status: no claim partition there
digest: 3deb27a1653bbb1387162b5a0e3dd23d4e5800561640c31f5610b2e7e54cd6b5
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/email-intake-workspaces.test.ts -t '^email inbox: a workspace'"'"'s mail \(E2\) > reads nothing of voc-workspaces but a workspace'"'"'s status: no claim partition there$'
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged), with vitest; `--reporter=verbose` was added to show the passing line. The author's tree was
not edited.

## Break

The email intake worker is given every read of voc-workspaces, not only a workspace's status. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/email-intake.ts
+++ b/voc-datalake/lib/stacks/email-intake.ts
@@ -1,1 +1,1 @@
-  grantWorkspaceStatusRead(role, props.workspacesTable);
+  props.workspacesTable.grantReadData(role);
```

## Red

```
   → expected [ { Action: [ …(8) ], …(2) } ] to strictly equal []
 FAIL  lib/stacks/email-intake-workspaces.test.ts > email inbox: a workspace's mail (E2) > reads nothing of voc-workspaces but a workspace's status: no claim partition there
AssertionError: expected [ { Action: [ …(8) ], …(2) } ] to strictly equal []
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/email-intake-workspaces.test.ts > email inbox: a workspace's mail (E2) > reads nothing of voc-workspaces but a workspace's status: no claim partition there 18ms
Test Files  1 passed (1)
Tests  1 passed | 3 skipped (4)
```

```
✓ lib/stacks/email-intake-workspaces.test.ts > email inbox: a workspace's mail (E2) > reads nothing of voc-workspaces but a workspace's status: no claim partition there 4ms
Test Files  1 passed (1)
Tests  1 passed | 3 skipped (4)
```

```
✓ lib/stacks/email-intake-workspaces.test.ts > email inbox: a workspace's mail (E2) > reads nothing of voc-workspaces but a workspace's status: no claim partition there 8ms
Test Files  1 passed (1)
Tests  1 passed | 3 skipped (4)
```

## Reasons

- **tests_item**: no IAM statement of the ingestion stack names an `INBOX#*` key or an `EMAIL_INBOX` condition on
  voc-workspaces, and every statement of the worker's role on voc-workspaces is held to `dynamodb:Attributes` (the
  status read).
- **real_path**: the ingestion stack's own synthesized template (`synthIngestionStacks` with an inbound domain), its
  IAM policies read from it, so the grants in `email-intake.ts` are what is measured.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the refused key and condition are the test's literals; the attribute rule is read from each
  statement.
- **stable_3x**: three green runs, each alone. A synth in process: no clock, network or AWS call.
- **runs_in_gate**: an `it` in `lib/stacks/`, under the cdk suite's include, with no skip or only.
