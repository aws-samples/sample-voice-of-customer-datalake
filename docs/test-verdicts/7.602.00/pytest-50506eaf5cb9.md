---
item: 7.602.00
test: voc-datalake/lambda/aggregator/test/test_text_score.py::test_a_row_stored_with_a_text_score_reverses_as_it_arrived
digest: b2a8fd2d4f73279f4bc95fab4f833918693bf9f3036cd755373dcea1fbabd192
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The aggregator failed every record of a re-imported CSV (from a user's report and patch; the owner's yes, 12-15): the Dashboard stayed empty while enrichment succeeded.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/aggregator/test/test_text_score.py::test_a_row_stored_with_a_text_score_reverses_as_it_arrived
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 64's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 53ac56bdd.

## Break

a score stored as numeric text is passed on as text

```diff
--- a/voc-datalake/lambda/aggregator/handler.py
+++ b/voc-datalake/lambda/aggregator/handler.py
@@ -1134,1 +1134,1 @@
-    return stored if parsed is None else parsed
+    return stored  # voc-eval break
```

## Red

```
__________ test_a_row_stored_with_a_text_score_reverses_as_it_arrived __________
<scratch>/voc-datalake/lambda/aggregator/test/test_text_score.py:116: in test_a_row_stored_with_a_text_score_reverses_as_it_arrived
    assert (arrived, removed) == ({'status': 'success'}, {'status': 'success'})
E   AssertionError: assert ('ClientError', 'TypeError') == ({'status': '...': 'success'})
E     
E     At index 0 diff: 'ClientError' != {'status': 'success'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/aggregator/test/test_text_score.py::test_a_row_stored_with_a_text_score_reverses_as_it_arrived
============================== 1 failed in 1.26s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/aggregator/test/test_text_score.py::test_a_row_stored_with_a_text_score_reverses_as_it_arrived
============================== 1 passed in 1.24s ===============================
```

```
============================== 1 passed in 1.29s ===============================
```

```
============================== 1 passed in 1.25s ===============================
```

## Reasons

- **Tests the item.** A row stored with a text score reverses as it arrived.
- **Real path.** Drives the real aggregator (record_handler, _image_score, process_partial_response) on moto's DynamoDB tables, and the processor's real Powertools idempotency over a moto store, local cache off.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a score stored as numeric text is passed on as text), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 64 as 7.602.00 (at 53ac56bdd, tree 156bc207), the first record of this test. The Break, Red and Green above are this run's. From a user's report and patch.
- **Refitted** by voc-eval2/1 at 4eb4d7caf18563639092f51a545aad77e6f5cd79: the Break above is the earlier one's rule on the code as 7.610.00 left it (text is never read as its number, now one return after finite_number_in); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
