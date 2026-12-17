---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_more_records_of_the_tree_in_one_second_than_the_answer_holds_are_all_read[first]
digest: d7133a8bfb9701b215593bbf474c24effb27069e5cf5ad8d66735c05744e4327
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 82a246a34273c7d7828e0f5302f75ea0e30a893a
tree: d1145a68a23445fe17ba1ab99e5862d808ddbcf9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_more_records_of_the_tree_in_one_second_than_the_answer_holds_are_all_read[first]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's a21d6448ca9cf3e92aa1869e1241d27fe0cd2f16 (tree e11753dc), the gate's own pinned command. The author's tree was not edited.

## Break

the old cut at five, inside the second In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
@@ -279,1 +279,1 @@
-        if past_newest and (len(views) >= MAX_RECORDS or newest_only):
+        if len(views) >= MAX_RECORDS or (past_newest and newest_only):
```

## Red

```
_ test_more_records_of_the_tree_in_one_second_than_the_answer_holds_are_all_read[first] _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py:240: in test_more_records_of_the_tree_in_one_second_than_the_answer_holds_are_all_read
    assert [sorted(view) for view in views[5:]] == [['key', 'listed_at', 'verdict']], views[5:]
E   AssertionError: []
E   assert [] == [['key', 'lis...', 'verdict']]
E     
E     Right contains one more item: ['key', 'listed_at', 'verdict']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_more_records_of_the_tree_in_one_second_than_the_answer_holds_are_all_read[first]
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_more_records_of_the_tree_in_one_second_than_the_answer_holds_are_all_read[first]
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the old cut at five, inside the second).
- **real_path**: it drives the product's own code (gate_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `` (AssertionError: [])
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree d1145a68 at 82a246a34273c7d7828e0f5302f75ea0e30a893a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
