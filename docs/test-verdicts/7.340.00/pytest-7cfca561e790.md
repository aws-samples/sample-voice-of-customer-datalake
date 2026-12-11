---
item: 7.340.00
test: voc-datalake/lambda/email_intake/test/test_state_config_read.py::test_a_missing_row_reads_the_defaults_and_off_once
digest: a3f89f7ca59e8fa785e7a204b0d2318304a85112292bd04e496eaf4725b714cd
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_state_config_read.py::test_a_missing_row_reads_the_defaults_and_off_once
```

Every run below is this command, run from the root of a scratch tree checked out at 0999139bb (voc-lead's carry of E3 as 7.340.00, committed, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

`caps` reads the settings row itself, beside `address_on`'s read. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/state.py
+++ b/voc-datalake/lambda/email_intake/state.py
@@ -173,1 +173,1 @@
-            self._caps = caps_from_row(self._config())
+            self._caps = caps_from_row(self._aggregates.get(self._config_key()).get('Item'))
```

## Red

```
______________ test_a_missing_row_reads_the_defaults_and_off_once ______________
<scratch>/voc-datalake/lambda/email_intake/test/test_state_config_read.py:29: in test_a_missing_row_reads_the_defaults_and_off_once
    assert get.call_count == 1
E   AssertionError: assert 2 == 1
E    +  where 2 = <MagicMock name='get' id='264730663746736'>.call_count
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_state_config_read.py::test_a_missing_row_reads_the_defaults_and_off_once
============================== 1 failed in 0.31s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_state_config_read.py::test_a_missing_row_reads_the_defaults_and_off_once
============================== 1 passed in 0.28s ===============================
```

```
============================== 1 passed in 0.27s ===============================
```

```
============================== 1 passed in 0.28s ===============================
```

## Reasons

- **tests_item**: with no settings row, the address is off and the caps are the defaults, from one read.
- **real_path**: the email intake worker's own `IntakeState` for a workspace (the watermarks and aggregates tables in moto), its `address_on` and `caps` called as the worker calls them, with the aggregates view's `get` wrapped to count its reads.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected answers and the read count are the test's literals and the wrapper's record, not
  values the state computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/email_intake/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
