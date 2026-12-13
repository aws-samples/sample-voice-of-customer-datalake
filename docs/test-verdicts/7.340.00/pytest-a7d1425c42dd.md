---
item: 7.340.00
test: voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_a_bccd_workspace_address_is_that_workspaces
digest: 52a1aeeb2de5f244942d3152a151c8e8a7029dc217219120513af27ea3baa3f4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Email intake per workspace, part 3 (E3): an email is routed on SES's envelope recipients.
- The intake queue's message is SES's receipt notification of the rule's S3 action (`notificationType` `Received`),
  naming its object under `inbound/` and the envelope recipients (`receipt.recipients`: its strings; a list with none
  is an empty envelope; anything else, no envelope). Any other notification names no email; an S3 event is read as
  before and names no envelope.
- The local parts at the inbound domain that route are the envelope's (lower-cased, tag dropped; in SES's order for
  the five-workspace cap): a Bcc'd workspace address is that workspace's, and a workspace address in the headers that
  the envelope does not name is not.
- Without an envelope, an email whose headers name a workspace inbox is decided for no one and kept in `inbound/`
  (`kept`, `no_envelope`), its message coming back after 15 minutes; one naming none is the deployment's, as before.
  A message queued both ways in the cut-over is decided once.
- The deployment's channel is the alias the email was delivered to (the envelope's), and every local part a
  workspace claims, routed or not, is kept out of it.
- The rule's S3 action publishes to the intake topic, which only this rule may publish to, delivered raw to the
  intake queue, which only the topic may send to.
- A workspace inbox's settings row is read once per state: `address_on` and `caps` share it (`_config`).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_a_bccd_workspace_address_is_that_workspaces
```

Every run below is this command, run from the root of a scratch tree checked out at 0999139bb (voc-lead's carry of E3 as 7.340.00, committed, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Every email is routed on its headers, the envelope ignored. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/intake.py
+++ b/voc-datalake/lambda/email_intake/intake.py
@@ -475,1 +475,1 @@
-    delivered = None if envelope is None else tuple(mime.envelope_aliases(envelope, ctx.inbox_domain))
+    delivered = None
```

## Red

```
_______________ test_a_bccd_workspace_address_is_that_workspaces _______________
<scratch>/voc-datalake/lambda/email_intake/test/test_envelope_routing.py:50: in test_a_bccd_workspace_address_is_that_workspaces
    assert [(m.get('source_channel'), m.get('workspace_id')) for m in queued(aws)] == [('acme', WS_A)]
E   AssertionError: assert [('feedback', None)] == [('acme', 'ws...2Y4A5B6C7D8')]
E     
E     At index 0 diff: ('feedback', None) != ('acme', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_a_bccd_workspace_address_is_that_workspaces
============================== 1 failed in 0.95s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_a_bccd_workspace_address_is_that_workspaces
============================== 1 passed in 1.11s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 1.26s ===============================
```

## Reasons

- **tests_item**: an email whose headers name no one at the domain, delivered to `acme@` (Bcc'd), is accepted and queued for A with channel `acme`.
- **real_path**: the email intake worker's own `intake.process_email` with the routed context of the suite's conftest (workspaces A `acme` and B `bikes` claimed and on, the watermarks, aggregates, raw bucket and processing queue in moto), so its own envelope reading, routing, state and queueing run.
- **fails_on_break**: with the break above, the test is red at its own check (Red: the one message queued is the deployment's, with no `workspace_id`, a KeyError at the test's read of it).
- **not_tautology**: the expected owners, channels, outcomes and tuples are the test's literals or messages and objects read back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/email_intake/test/` under the testpaths, with no skip mark.
- **Judged on its rewrite** by voc-eval2/1 at train 48's 6e6183324 (7.561.00): the test was REJECTed (pytest-a7d1425c42dd.reject-1.md) because no break of its rule was red at its own assertion; 7.561.00 rewrote it to the shape fix that record named. The Break above is that record's, and the Red and Green are this run's.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
