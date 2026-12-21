---
item: 7.610.00
test: voc-datalake/lambda/processor/test/test_handler_mutation.py::TestRecordHandlerIdempotency::test_an_answer_from_the_store_is_a_replay_that_links_its_file_and_is_counted
digest: 8b6ac24291bb44418374f6613dff507d24cf8d20629452ed037859d738801c93
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: b737a8ada2cba6f5487fe5806c9c6a3db1b48354
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_handler_mutation.py::TestRecordHandlerIdempotency::test_an_answer_from_the_store_is_a_replay_that_links_its_file_and_is_counted
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the replay not counted In the scratch tree:

```diff
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1501,1 +1501,1 @@
-        count_metric("IdempotencyReplayed")
+        pass
```

## Red

```
_ TestRecordHandlerIdempotency.test_an_answer_from_the_store_is_a_replay_that_links_its_file_and_is_counted _
<scratch>/voc-datalake/lambda/processor/test/test_handler_mutation.py:1039: in test_an_answer_from_the_store_is_a_replay_that_links_its_file_and_is_counted
    assert _replayed_metrics(metrics) == [call(name='IdempotencyReplayed', unit='Count', value=1)]
E   AssertionError: assert [] == [call(name='I...nt', value=1)]
E     
E     Right contains one more item: call(name='IdempotencyReplayed', unit='Count', value=1)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/processor/test/test_handler_mutation.py::TestRecordHandlerIdempotency::test_an_answer_from_the_store_is_a_replay_that_links_its_file_and_is_counted
============================== 1 failed in 2.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_handler_mutation.py::TestRecordHandlerIdempotency::test_an_answer_from_the_store_is_a_replay_that_links_its_file_and_is_counted
============================== 1 passed in 2.17s ===============================
```

```
============================== 1 passed in 2.12s ===============================
```

```
============================== 1 passed in 2.23s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the replay not counted).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert [] == [call(name='I...nt', value=1)])
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree febaa49f at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
