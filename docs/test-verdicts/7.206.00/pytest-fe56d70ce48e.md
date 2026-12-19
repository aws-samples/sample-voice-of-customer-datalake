---
item: 7.206.00
test: voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_lock_renewal_that_fails_stops_the_apply_and_leaves_the_rest
digest: 07ea2b43d4c1a2cd1f660f3e6c86797e69f710aa6be768e282fdc708b51e7b32
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A fix in the csv_links DLQ redrive (7.205.00 in this tree). Its run lock, which `put_free_lock` lets another run take once it is an hour old, was never renewed, though a default `--apply` can outlast that hour, so a second redrive could start beside a long first one. Now an apply renews the lock every 10 minutes on the wall clock that its staleness uses (never the monotonic clock, which stops while the machine sleeps). A lock another run took over, or one this run cannot renew, stops the run at that point: the batches not reached are left in the queue, the report says why, and the exit code is 1. The scan is bounded to one renewal period.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_lock_renewal_that_fails_stops_the_apply_and_leaves_the_rest
```

Every run below is this command, run from the root of a scratch tree checked out at 46e47f43a (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. Before the breaks the file's 16 tests passed there. The author's
tree was not edited.

## Break

Only a takeover stops the run; a renewal that fails for another reason (the store throttling it) escapes. (Refitted at train 47's (A), 688a5a0a4: A lock renewal that the store refuses (throttled) is swallowed and the apply goes on past a lock it could not renew; only a takeover stops the run.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/redrive_csv_links.py
+++ b/voc-datalake/scripts/retention/redrive_csv_links.py
@@ -389,1 +389,3 @@
-                except (RedriveLocked, ClientError, BotoCoreError) as lost:
+                except (ClientError, BotoCoreError):
+                    pass
+                except RedriveLocked as lost:
```

## Red

```
______ test_a_lock_renewal_that_fails_stops_the_apply_and_leaves_the_rest ______
<scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py:447: in test_a_lock_renewal_that_fails_stops_the_apply_and_leaves_the_rest
    assert (report.deleted, report.lock_lost, _visible(world)) == (1, True, 2)
E   assert (3, False, 0) == (1, True, 2)
E     
E     At index 0 diff: 3 != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_lock_renewal_that_fails_stops_the_apply_and_leaves_the_rest
============================== 1 failed in 3.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_lock_renewal_that_fails_stops_the_apply_and_leaves_the_rest
============================== 1 passed in 3.06s ===============================
```

```
============================== 1 passed in 3.11s ===============================
```

```
============================== 1 passed in 3.07s ===============================
```

## Reasons

- **tests_item**: a lock renewal the store throttles stops the run with its report (never an exception that loses it): one batch redriven, the rest left visible, and the report says the lock could not be renewed.
- **real_path**: the script's own `run`, `scan`, `apply_one` and `main` run over moto's SQS queue and DynamoDB
  tables, with the processor's own link writes (`shared/csv_links.link_batch`), audit row (`record_delete_once`) and
  lock (`put_free_lock`). The faked parts are only the edges: the clock, the store's refusals and the STS identity.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, keys, kinds and texts are the test's literals or rows read back from the
  tables, not values the script computed.
- **stable_3x**: three green runs, each alone. The clock is injected (no sleep, no wall-clock limit).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
