---
item: 7.340.00
test: voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_the_worker_ignores_an_ses_notification_for_another_bucket
digest: 2f2b51b12b459ab40ac7db1e5687da36d0e99eba1edc03c24d0d82ec93ccf214
verdict: ACCEPT
evaluator: voc-eval/248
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_the_worker_ignores_an_ses_notification_for_another_bucket
```

Every run below is this command, run from the root of a scratch tree checked out at 0999139bb (voc-lead's carry of E3 as 7.340.00, committed, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A notification for another bucket is handled as this bucket's.

```diff
diff --git a/voc-datalake/lambda/email_intake/handler.py b/voc-datalake/lambda/email_intake/handler.py
--- a/voc-datalake/lambda/email_intake/handler.py
+++ b/voc-datalake/lambda/email_intake/handler.py
@@ -173,7 +173,6 @@
     for bucket, key, envelope in notified_emails(str(record.get('body', ''))):
         if bucket != ctx.bucket:
             logger.warning('Notification for another bucket ignored')
-            continue
         try:
             if _handle_object(ctx, key, envelope).status == 'kept':
                 _retry_kept(ctx, record)
```

## Red

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_envelope_routing.py F         [100%]
voc-datalake/lambda/email_intake/test/test_envelope_routing.py:171: in test_the_worker_ignores_an_ses_notification_for_another_bucket
E   assert [{'id': 'em_0...00:00Z', ...}] == []
E     
E     Left contains one more item: {'id': 'em_02ef8598611a6cf417a0d1067030b147', 'source_platform': 'email_intake', 'text': 'Hello,\n\nThe checkout fails...my card. It says "card declined"\nalthough the card works everywhere else.', 'created_at': '2026-03-02T09:00:00Z', ...}
E     Use -v to get more diff
FAILED voc-datalake/lambda/email_intake/test/test_envelope_routing.py::test_the_worker_ignores_an_ses_notification_for_another_bucket
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_envelope_routing.py .         [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_envelope_routing.py .         [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_envelope_routing.py .         [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: SES's notification naming another bucket is done, and nothing is queued.
- **real_path**: the worker's own `handler.lambda_handler` on an SQS event, with the suite's routed context (moto), so its notification parsing, bucket check, decision, delete and retry run as in the Lambda.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected owners, channels, outcomes and tuples are the test's literals or messages and objects read back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/email_intake/test/` under the testpaths, with no skip mark.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.340.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.340.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
