---
item: 7.331.00
test: voc-datalake/lambda/api/test/test_email_inbox_not_deployed.py::test_the_address_is_on_when_deployed_with_its_row_and_claim
digest: 6649c5e945be8e0818dea2e444d2c6391cd402f32aa63c4ea0c578b60b84d7f8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 688a5a0a4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_email_inbox_not_deployed.py::test_the_address_is_on_when_deployed_with_its_row_and_claim
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The inbox's deployment check is inverted. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2565,2 +2565,2 @@
-    return (bool(INBOUND_EMAIL_DOMAIN) and caps_row.get(inbox.ADDRESS_ENABLED) is True and bool(slug)
-            and claimed_by(table, slug) == ws)
+    return (not INBOUND_EMAIL_DOMAIN and caps_row.get(inbox.ADDRESS_ENABLED) is True and bool(slug)
+            and claimed_by(table, slug) == ws)
```

## Red

```
_________ test_the_address_is_on_when_deployed_with_its_row_and_claim __________
<scratch>/voc-datalake/lambda/api/test/test_email_inbox_not_deployed.py:26: in test_the_address_is_on_when_deployed_with_its_row_and_claim
    assert settings_handler._address_on(_claims_named(WS), ON, 'acme', WS) is True
E   AssertionError: assert False is True
E    +  where False = <function _address_on at 0xfc37bb9fb110>(<MagicMock id='277316290348096'>, {'address_enabled': True}, 'acme', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E    +    where <function _address_on at 0xfc37bb9fb110> = settings_handler._address_on
E    +    and   <MagicMock id='277316290348096'> = _claims_named('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
FAILED <scratch>/voc-datalake/lambda/api/test/test_email_inbox_not_deployed.py::test_the_address_is_on_when_deployed_with_its_row_and_claim
============================== 1 failed in 0.58s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_email_inbox_not_deployed.py::test_the_address_is_on_when_deployed_with_its_row_and_claim
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

## Reasons

- **tests_item**: with the inbox deployed, a row saying on and the claim naming the workspace, the address is on.
- **real_path**: the settings Lambda's own `_address_on`, the one rule of its page and its save, on a table stand-in answering the claim, with `INBOUND_EMAIL_DOMAIN` set or unset as the deployment's environment sets it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, ids and answers are the test's literals and the stand-ins' calls, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (stand-ins, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
