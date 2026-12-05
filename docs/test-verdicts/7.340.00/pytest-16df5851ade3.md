---
item: 7.340.00
test: voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_without_an_envelope_an_email_naming_a_workspace_inbox_is_kept_undecided
digest: 7650589aae201bcb781a7148f8271f84a2948a28674a357cd87b3d7bc80cb179
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: df3b7bf75
tree: 5c332b8ad31c36167a23f16975dc69dd4eacb739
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_without_an_envelope_an_email_naming_a_workspace_inbox_is_kept_undecided
```

Every run below is this command, run from the root of a scratch tree checked out at df3b7bf75 (its files made equal to the author's staged tree, 5c332b8a, nothing unstaged there). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

An email without an envelope is decided on its headers, a workspace inbox included. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/intake.py
+++ b/voc-datalake/lambda/email_intake/intake.py
@@ -458,1 +458,1 @@
-    if envelope is None and workspaces:
+    if False:
```

## Red

```
_ test_without_an_envelope_an_email_naming_a_workspace_inbox_is_kept_undecided _
<scratch>/voc-datalake/lambda/email_intake/test/test_envelope_routing.py:90: in test_without_an_envelope_an_email_naming_a_workspace_inbox_is_kept_undecided
    assert (outcome.status, outcome.reason) == ('kept', 'no_envelope')
E   AssertionError: assert ('accepted', '') == ('kept', 'no_envelope')
E     
E     At index 0 diff: 'accepted' != 'kept'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_without_an_envelope_an_email_naming_a_workspace_inbox_is_kept_undecided
============================== 1 failed in 0.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_without_an_envelope_an_email_naming_a_workspace_inbox_is_kept_undecided
============================== 1 passed in 0.31s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

## Reasons

- **tests_item**: without an envelope, an email whose headers name `acme@` and `feedback@` is kept (`no_envelope`): nothing queued, no dedupe row.
- **real_path**: the email intake worker's own `intake.process_email` with the routed context of the suite's conftest (workspaces A `acme` and B `bikes` claimed and on, the watermarks, aggregates, raw bucket and processing queue in moto), so its own envelope reading, routing, state and queueing run.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected owners, channels, outcomes and tuples are the test's literals or messages and objects read back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/email_intake/test/` under the testpaths, with no skip mark.
