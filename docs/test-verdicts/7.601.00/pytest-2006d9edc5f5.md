---
item: 7.601.00
test: voc-datalake/lambda/email_intake/test/test_freeze_read_once.py::test_route_marked_given_the_freeze_answer_reads_no_freeze_row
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_freeze_read_once.py::test_route_marked_given_the_freeze_answer_reads_no_freeze_row
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 64's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 53ac56bdd.

## Break

route_marked reads the freeze row though its caller gave the answer

```diff
diff --git a/voc-datalake/lambda/shared/workspace_routing.py b/voc-datalake/lambda/shared/workspace_routing.py
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -291,7 +291,7 @@
     window a second read would close: M3's mark is written under its own freeze row (the mark's transaction requires
     it), and under a mark only the close lifts that row, so "no freeze row" then a mark is the closed move."""
     mark = consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES)
-    if mark is None or (deployment_frozen(workspaces) if frozen is None else frozen):
+    if mark is None or deployment_frozen(workspaces):  # voc-eval break
         return None
     return route_workspace_id(workspaces, mark.get(MIGRATED_TO))
 
```

## Red

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_read_once.py F         [100%]
voc-datalake/lambda/email_intake/test/test_freeze_read_once.py:98: in test_route_marked_given_the_freeze_answer_reads_no_freeze_row
E   AssertionError: assert ('ws_01M9ARCS...HH2WG2Q6T', 1) == ('ws_01M9ARCS...HH2WG2Q6T', 0)
E     
E     At index 1 diff: 1 != 0
E     Use -v to get more diff
FAILED voc-datalake/lambda/email_intake/test/test_freeze_read_once.py::test_route_marked_given_the_freeze_answer_reads_no_freeze_row
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `workspace_routing.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_read_once.py .         [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_read_once.py .         [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_read_once.py .         [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Route marked given the freeze answer reads no freeze row.
- **Real path.** Drives the real email intake worker (handler.lambda_handler, intake.deployment_context) and shared/workspace_routing.route_marked on moto's DynamoDB, S3 and SQS, the freeze row's reads counted by a wrapper of the table.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (route_marked reads the freeze row though its caller gave the answer), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 64 as 7.601.00 (at 53ac56bdd, tree 156bc207), the first record of this test. The Break, Red and Green above are this run's.
