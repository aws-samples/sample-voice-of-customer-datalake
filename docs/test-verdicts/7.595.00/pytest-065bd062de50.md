---
item: 7.595.00
test: voc-datalake/lambda/email_intake/test/test_freeze_deferral.py::test_while_the_freeze_stands_an_alias_email_waits_and_nothing_is_written[marked]
digest: 4dda013d55501480633816e97c8c3424ac4af2883fbb6f206558e29c17fdadd8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 53ac56bdd
tree: 156bc207b8307b5dcab8925d7a012e1310d7d884
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's follow-up 1 (12-14, "Yes, all four"): the email intake holds its own mail while M3's freeze row stands, so no email is decided for the deployment after the delta and no operator ho…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/email_intake/test/test_freeze_deferral.py::test_while_the_freeze_stands_an_alias_email_waits_and_nothing_is_written[marked]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 63's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3659d1933.

## Break

The frozen branch of handler._defer no longer returns after its metric and log, so it falls through to count 'deferred' on the deployment's state.

```diff
diff --git a/voc-datalake/lambda/email_intake/handler.py b/voc-datalake/lambda/email_intake/handler.py
--- a/voc-datalake/lambda/email_intake/handler.py
+++ b/voc-datalake/lambda/email_intake/handler.py
@@ -185,8 +185,7 @@
     if frozen:
         # (7.595.00) nothing is written while M3's freeze stands, not even this deferral's count
         metrics.add_metric(name='EmailDeferredFrozen', unit='Count', value=1)
-        logger.info("Email deferred: M3's freeze stands", extra={'reason': error.reason})
-        return
+        logger.info("Email deferred: M3's freeze stands", extra={'reason': error.reason})  # voc-eval break
     # (each target that deferred counts its own: a workspace's cap never bumps the deployment's counters, E2; once
     # moved the deployment's part is default's state there, 7.586.00. The fallback is never reached: a deferral raises
     # only inside process_email's targets, which sets ``states`` to every one that deferred before raising it.)
```

## Red

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py F          [100%]
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py:104: in test_while_the_freeze_stands_an_alias_email_waits_and_nothing_is_written
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py:94: in _waits
E   AssertionError: assert ([], [{'pk': ...bled': True}]) == ([], [{'pk': ...bled': True}])
E     
E     At index 1 diff: [{'pk': 'EMAIL_INBOX#acme', 'sk': 'META', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}, {'pk': 'EMAIL_INBOX#bikes', 'sk': 'META', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'}, {'pk': 'EMAIL_INTAKE#stats', 'sk': '2026-03-02', 'deferred': Decimal('1'), 'ttl': Decimal('1805112000')}, {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS#email_intake', 'sk': 'config', 'addre
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/email_intake/test/test_freeze_deferral.py::test_while_the_freeze_stands_an_alias_email_waits_and_nothing_is_written[marked]
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py .          [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py .          [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py .          [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** While the freeze stands an alias email waits and nothing is written.
- **Real path.** Drives the real email intake worker (handler.lambda_handler, intake.deployment_context and shared/migration_freeze) on moto's DynamoDB, S3 and SQS; only the queue's visibility change and the metrics are recorded.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the frozen branch of handler._defer no longer returns after its metric and log, so it falls through to count 'deferred' on the deployment's state), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 63 as 7.595.00 (at 3659d1933, tree 0201ea9e), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at a58e37060, tree 7f82ff69): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 53ac56bdd, tree 156bc207): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
