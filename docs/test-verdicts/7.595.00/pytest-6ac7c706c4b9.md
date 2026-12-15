---
item: 7.595.00
test: voc-datalake/lambda/email_intake/test/test_freeze_deferral.py::test_the_freeze_retry_outlasts_the_longest_freeze_within_the_queues_receives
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_freeze_deferral.py::test_the_freeze_retry_outlasts_the_longest_freeze_within_the_queues_receives
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 63's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3659d1933.

## Break

FREEZE_RETRY_SECONDS drops from 90 to 30 minutes.

```diff
diff --git a/voc-datalake/lambda/email_intake/handler.py b/voc-datalake/lambda/email_intake/handler.py
--- a/voc-datalake/lambda/email_intake/handler.py
+++ b/voc-datalake/lambda/email_intake/handler.py
@@ -52,7 +52,7 @@
 #: as long as its hold's cap and the steps outside it within the queue's receives, with one left to decide it, two for
 #: a model-budget deferral and one spare for a failed receive (a throttle, a model error; test_freeze_deferral.py
 #: holds the count); past that the alarmed intake DLQ keeps it.
-FREEZE_RETRY_SECONDS: Final = 5400
+FREEZE_RETRY_SECONDS: Final = 1800  # voc-eval break
 #: A kept email's message (E3: no envelope, its headers naming a workspace inbox) comes back after this long: by then
 #: its SES notification has decided it (the retry finds its object gone), else it ends in the alarmed DLQ.
 KEPT_RETRY_SECONDS: Final = 900
```

## Red

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py F          [100%]
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py:158: in test_the_freeze_retry_outlasts_the_longest_freeze_within_the_queues_receives
E   AssertionError: assert (13 + 4) <= 9
E    +  where 9 = int('9')
FAILED voc-datalake/lambda/email_intake/test/test_freeze_deferral.py::test_the_freeze_retry_outlasts_the_longest_freeze_within_the_queues_receives
========================= 1 failed, 1 warning in 0.14s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py .          [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py .          [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py .          [100%]
========================= 1 passed, 1 warning in 0.11s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The freeze retry outlasts the longest freeze within the queues receives.
- **Real path.** Drives the real email intake worker (handler.lambda_handler, intake.deployment_context and shared/migration_freeze) on moto's DynamoDB, S3 and SQS; only the queue's visibility change and the metrics are recorded.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (fREEZE_RETRY_SECONDS drops from 90 to 30 minutes), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 63 as 7.595.00 (at 3659d1933, tree 0201ea9e), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at a58e37060, tree 7f82ff69): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 53ac56bdd, tree 156bc207): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
