---
item: 7.340.00
test: voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_an_empty_envelope_is_delivered_nowhere_at_the_domain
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_an_empty_envelope_is_delivered_nowhere_at_the_domain
```

Every run below is this command, run from the root of a scratch tree checked out at df3b7bf75 (its files made equal to the author's staged tree, 5c332b8a, nothing unstaged there). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

An envelope with no address is read as no envelope. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/handler.py
+++ b/voc-datalake/lambda/email_intake/handler.py
@@ -73,1 +73,1 @@
-    return tuple(r for r in recipients if isinstance(r, str))
+    return tuple(r for r in recipients if isinstance(r, str)) or None
```

## Red

```
__________ test_an_empty_envelope_is_delivered_nowhere_at_the_domain ___________
<scratch>/voc-datalake/lambda/email_intake/test/test_envelope_routing.py:123: in test_an_empty_envelope_is_delivered_nowhere_at_the_domain
    assert handler.notified_emails(json.dumps(body)) == [(BUCKET, 'inbound/abc', ())]
E   AssertionError: assert [('test-inbou...d/abc', None)] == [('test-inbou...und/abc', ())]
E     
E     At index 0 diff: ('test-inbound-bucket', 'inbound/abc', None) != ('test-inbound-bucket', 'inbound/abc', ())
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_an_empty_envelope_is_delivered_nowhere_at_the_domain
============================== 1 failed in 0.33s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_an_empty_envelope_is_delivered_nowhere_at_the_domain
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

## Reasons

- **tests_item**: a notification with no recipient string is an empty envelope (not none), and an email with an empty envelope is the deployment's, accepted.
- **real_path**: the worker's own `handler.notified_emails`, the parser of every message the intake queue hands it, on SES's receipt notification as the topic delivers it raw (and an S3 event as before). And `intake.process_email` with the routed context.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected owners, channels, outcomes and tuples are the test's literals or messages and objects read back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/email_intake/test/` under the testpaths, with no skip mark.
