---
item: 7.478.00
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_lock_that_cannot_be_released_is_said_in_the_report_and_the_run_goes_on
digest: ee9327ca61a88bc267d5118ddb55a1c6d8d70d246f2f5c56b4c499cc09d0ad9a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 698db5706
tree: 25b4f4f77d93f4c95c05143483be2f1e07a8f1c7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, option C part 2 (the owner's 12-08 decision; voc-lead's 18:46 (b)): `expire_processed.py
expire-processed [--apply]` deletes each of default's processed copies on its source's own date (90 days, at the next
day's midnight UTC). Opening checks by name before any write; each copy judged by a HEAD (due, waiting, unstamped,
malformed); a due copy deleted as the bucket's rule deletes (a delete marker, only while the version read is current,
an upload landed in between never hidden), under one hold of the migration lock per page with a due copy; each delete's
contentless record pending before and deleted or changed after; a refusal or an AWS fault stops by name with its
counts; a completed apply settles the records a stop left pending as `not_current`; an applied run recorded with its
operator.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_lock_that_cannot_be_released_is_said_in_the_report_and_the_run_goes_on
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's staged train 31 tree (25b4f4f77: 698db5706 with its landing fixes), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A lock that cannot be released stops the run. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -227,2 +227,3 @@
-        except (ClientError, BotoCoreError):
-            state.released = False  # it frees itself once stale; the report says so
+        except (ClientError, BotoCoreError) as error:
+            state.released = False  # it frees itself once stale; the report says so
+            stopped = {'status': m1.ERROR, 'error_code': m1.s0.error_code(error)}
```

## Red

```
_ test_a_lock_that_cannot_be_released_is_said_in_the_report_and_the_run_goes_on _
<scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py:229: in test_a_lock_that_cannot_be_released_is_said_in_the_report_and_the_run_goes_on
    assert (report['status'], report['lock_released'], report['processed']['expired']) == ('ready', False, 2)
E   AssertionError: assert ('error', False, 1) == ('ready', False, 2)
E     
E     At index 0 diff: 'error' != 'ready'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_lock_that_cannot_be_released_is_said_in_the_report_and_the_run_goes_on
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_lock_that_cannot_be_released_is_said_in_the_report_and_the_run_goes_on
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

## Reasons

- **tests_item**: a release that fails is said (`lock_released: false`) and the run goes on to its end, both deletes made.
- **real_path**: option C part 2's own command (`scripts/workspaces/expire_processed.py` `expire_processed_step`) on its injected store of fakes, as the runner calls it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
