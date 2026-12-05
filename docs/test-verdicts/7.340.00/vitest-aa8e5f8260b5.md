---
item: 7.340.00
test: voc-datalake/lib/stacks/email-intake-envelope.test.ts::email inbox: routed on the envelope (E3) > lets only this rule publish to the topic
digest: 5aa3ab83510eecaa47175e7bafb923dc0b1353f6613401477b37691b4bd5dc38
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

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/email-intake-envelope.test.ts -t '^email inbox: routed on the envelope \(E3\) > lets only this rule publish to the topic$'
```

Every run below is this command, run from the root of a scratch tree checked out at df3b7bf75 (its files made equal to the author's staged tree, 5c332b8a, nothing unstaged there), with vitest; `--reporter=verbose` was added to show the passing line. The author's tree was
not edited.

## Break

SES's publish to the intake topic is no longer held to this account. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/email-intake.ts
+++ b/voc-datalake/lib/stacks/email-intake.ts
@@ -1,1 +1,1 @@
-    sid: 'SesPublishesReceiptNotifications',
-    principals: [new iam.ServicePrincipal('ses.amazonaws.com')],
-    actions: ['sns:Publish'],
-    resources: [topic.topicArn],
-    conditions: {
-      StringEquals: { 'aws:SourceAccount': cdk.Aws.ACCOUNT_ID },
+    sid: 'SesPublishesReceiptNotifications',
+    principals: [new iam.ServicePrincipal('ses.amazonaws.com')],
+    actions: ['sns:Publish'],
+    resources: [topic.topicArn],
+    conditions: {
```

## Red

```
   → expected undefined to strictly equal { Object (aws:SourceAccount) }
 FAIL  lib/stacks/email-intake-envelope.test.ts > email inbox: routed on the envelope (E3) > lets only this rule publish to the topic
AssertionError: expected undefined to strictly equal { Object (aws:SourceAccount) }
- Expected:
+ Received:
     55|     expect(sesPublish[0]?.Condition?.StringEquals).toStrictEqual({ 'aw…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/email-intake-envelope.test.ts > email inbox: routed on the envelope (E3) > lets only this rule publish to the topic 3ms
Test Files  1 passed (1)
Tests  1 passed | 11 skipped (12)
```

```
✓ lib/stacks/email-intake-envelope.test.ts > email inbox: routed on the envelope (E3) > lets only this rule publish to the topic 9ms
Test Files  1 passed (1)
Tests  1 passed | 11 skipped (12)
```

```
✓ lib/stacks/email-intake-envelope.test.ts > email inbox: routed on the envelope (E3) > lets only this rule publish to the topic 7ms
Test Files  1 passed (1)
Tests  1 passed | 11 skipped (12)
```

## Reasons

- **tests_item**: the topic's policy has exactly one statement letting SES publish: `sns:Publish`, held to this account (`aws:SourceAccount`) and to this receipt rule (`aws:SourceArn`).
- **real_path**: the ingestion stack's own synthesized template (with an inbound domain), its topic policy,
  subscription and queue policy read from it, so the resources in `email-intake.ts` are what is measured.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected actions, conditions and properties are the test's literals, compared with the
  template's.
- **stable_3x**: three green runs, each alone. A synth in process: no clock, network or AWS call.
- **runs_in_gate**: an `it` in `lib/stacks/`, under the cdk suite's include, with no skip or only.
