---
item: 7.473.00
test: voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheDeploymentsSenderRows::test_the_addresss_rows_of_the_window_are_deleted
digest: 7f46cda3a253ee324ebd8196605d1f2dceaaa4e8df5e6bcebd08dbfd900820db
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The D5 bug rows, part 1: an erasure by email now reaches the email inbox's per-sender counters, the row 7.447.00 named and left unfixed (TENETS.md D5).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheDeploymentsSenderRows::test_the_addresss_rows_of_the_window_are_deleted
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 30's frozen tip (the `tree` above) with its staged landing fix (tree ad970e4a) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 5a86bab0d.

## Break

The deployment's job never erases the deployment's own sender rows (its first step skips them but still marks them done).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/email_senders.py b/voc-datalake/lambda/jobs/retention/email_senders.py
--- a/voc-datalake/lambda/jobs/retention/email_senders.py
+++ b/voc-datalake/lambda/jobs/retention/email_senders.py
@@ -107,7 +107,7 @@
         if not cursor:
             here = workspaces.start(self._run, self._clock)
             if only is None:
-                self._erase_in(None)
+                pass  # voc-eval break
                 here[DEPLOYMENT_DONE] = True
             return here
         here = dict(cursor)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestTheDeploymentsSenderRows.test_the_addresss_rows_of_the_window_are_deleted _
voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py:105: in test_the_addresss_rows_of_the_window_are_deleted
    assert _sources(watermarks) & rows == set()
E   AssertionError: assert {'email_intak...1#2026-12-09'} == set()
E     
E     Extra items in the left set:
E     'email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-05'
E     'email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-09'
E     'email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-07'
E     'email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-04'
E     'email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-06'
E     'email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-08'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheDeploymentsSenderRows::test_the_addresss_rows_of_the_window_are_deleted
============================== 1 failed in 0.57s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py .   [100%]

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py .   [100%]

============================== 1 passed in 0.56s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py .   [100%]

============================== 1 passed in 0.64s ===============================
```

## Reasons

- **Tests the item.** The addresss rows of the window are deleted.
- **Real path.** The real retention worker's email-sender step (lambda/jobs/retention/email_senders.py) against moto, the deployment's, a listed workspace's and the migrating default's sender rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the deployment's job never erases the deployment's own sender rows (its first step skips them but still marks them done)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 30 as 7.473.00 (at 5a86bab0d, tree 627bd96c), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
