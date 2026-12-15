---
item: 7.601.00
test: voc-datalake/lambda/email_intake/test/test_freeze_read_once.py::test_after_the_move_one_freeze_read_and_the_email_is_defaults
digest: 569987307a54a6f60bd92c1a6480b097f2f12383e4dc7fa673b3342aece62baa
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

3h-M3, a follow-up to 7.595.00 (its landing review, the owner's yes): the email intake reads M3's freeze row once per email.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_freeze_read_once.py::test_after_the_move_one_freeze_read_and_the_email_is_defaults
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 64's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 53ac56bdd.

## Break

the intake asks route_marked to read the freeze row again after the move

```diff
diff --git a/voc-datalake/lambda/email_intake/intake.py b/voc-datalake/lambda/email_intake/intake.py
--- a/voc-datalake/lambda/email_intake/intake.py
+++ b/voc-datalake/lambda/email_intake/intake.py
@@ -473,7 +473,7 @@
         raise WorkspacesTableMissing
     if deployment_frozen(ctx.workspaces):
         raise MigrationFrozen
-    routed = route_marked(ctx.workspaces, frozen=False)
+    routed = route_marked(ctx.workspaces)  # voc-eval break
     if routed is None:
         return replace(ctx, move_read=True)
     return replace(ctx, state=ctx.state.in_workspace(routed.scope), routed=routed, move_read=True)
```

## Red

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_read_once.py F         [100%]
voc-datalake/lambda/email_intake/test/test_freeze_read_once.py:77: in test_after_the_move_one_freeze_read_and_the_email_is_defaults
E   assert 2 == 1
FAILED voc-datalake/lambda/email_intake/test/test_freeze_read_once.py::test_after_the_move_one_freeze_read_and_the_email_is_defaults
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `intake.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_read_once.py .         [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_read_once.py .         [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_read_once.py .         [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** After the move one freeze read and the email is defaults.
- **Real path.** Drives the real email intake worker (handler.lambda_handler, intake.deployment_context) and shared/workspace_routing.route_marked on moto's DynamoDB, S3 and SQS, the freeze row's reads counted by a wrapper of the table.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the intake asks route_marked to read the freeze row again after the move), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 64 as 7.601.00 (at 53ac56bdd, tree 156bc207), the first record of this test. The Break, Red and Green above are this run's.
