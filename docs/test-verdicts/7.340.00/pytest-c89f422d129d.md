---
item: 7.340.00
test: voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_an_envelope_address_is_matched_without_its_tag_and_case
digest: 2f2b51b12b459ab40ac7db1e5687da36d0e99eba1edc03c24d0d82ec93ccf214
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 6e6183324
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_an_envelope_address_is_matched_without_its_tag_and_case
```

Every run below is this command, run from the root of a scratch tree checked out at 0999139bb (voc-lead's carry of E3 as 7.340.00, committed, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

An address's case is kept when its local part and domain are read. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/mime.py
+++ b/voc-datalake/lambda/email_intake/mime.py
@@ -304,1 +304,1 @@
-        local, _, at = address.strip().lower().rpartition('@')
+        local, _, at = address.strip().rpartition('@')
```

## Red

```
_________ test_an_envelope_address_is_matched_without_its_tag_and_case _________
<scratch>/voc-datalake/lambda/email_intake/test/test_envelope_routing.py:72: in test_an_envelope_address_is_matched_without_its_tag_and_case
    assert _owners(aws) == [WS_A]
E   AssertionError: assert [''] == ['ws_01JC3Q8Z...X2Y4A5B6C7D8']
E     
E     At index 0 diff: '' != 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_an_envelope_address_is_matched_without_its_tag_and_case
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_an_envelope_address_is_matched_without_its_tag_and_case
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

## Reasons

- **tests_item**: an envelope recipient `ACME+support@` at the upper-cased domain routes to A.
- **real_path**: the email intake worker's own `intake.process_email` with the routed context of the suite's conftest (workspaces A `acme` and B `bikes` claimed and on, the watermarks, aggregates, raw bucket and processing queue in moto), so its own envelope reading, routing, state and queueing run.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected owners, channels, outcomes and tuples are the test's literals or messages and objects read back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/email_intake/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree efe02c90 at 6e6183324 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
