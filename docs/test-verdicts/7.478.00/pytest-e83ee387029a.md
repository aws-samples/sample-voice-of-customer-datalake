---
item: 7.478.00
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_fault_settling_the_pending_records_stops_with_its_code_and_the_counts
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_fault_settling_the_pending_records_stops_with_its_code_and_the_counts
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's staged train 31 tree (25b4f4f77: 698db5706 with its landing fixes), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A fault settling the pending records stops by its exception's type, not its code. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -197,3 +197,3 @@
-                    _settle_pending(store, ws, tally)
-                except (ClientError, BotoCoreError) as error:
-                    return stop(m1.ERROR, error_code=m1.s0.error_code(error))
+                    _settle_pending(store, ws, tally)
+                except (ClientError, BotoCoreError) as error:
+                    return stop(m1.ERROR, error_code=type(error).__name__)
```

## Red

```
_ test_a_fault_settling_the_pending_records_stops_with_its_code_and_the_counts _
<scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py:242: in test_a_fault_settling_the_pending_records_stops_with_its_code_and_the_counts
    assert (report['status'], report['error_code'], report['processed']['expired']) == (
E   AssertionError: assert ('error', 'ClientError', 2) == ('error', 'Pr...Exception', 2)
E     
E     At index 1 diff: 'ClientError' != 'ProvisionedThroughputExceededException'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_fault_settling_the_pending_records_stops_with_its_code_and_the_counts
============================== 1 failed in 0.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_fault_settling_the_pending_records_stops_with_its_code_and_the_counts
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

## Reasons

- **tests_item**: a fault reading the pending records stops with its code and the two deletes counted.
- **real_path**: option C part 2's own command (`scripts/workspaces/expire_processed.py` `expire_processed_step`) on its injected store of fakes, as the runner calls it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
