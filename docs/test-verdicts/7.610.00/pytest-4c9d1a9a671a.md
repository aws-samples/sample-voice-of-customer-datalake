---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_refused_read_is_kept_by_the_tasks_continuation
digest: 69f69a981161a6d55c218333aeaf2e80c68e72d6d8fb77408cc73ec09de11389
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: a21d6448ca9cf3e92aa1869e1241d27fe0cd2f16
tree: e11753dcf04c1787d0ce212e5520c8bbcd665b41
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_refused_read_is_kept_by_the_tasks_continuation
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

a continuation drops the refusal In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
@@ -449,1 +449,1 @@
-    if isinstance(refused, str) and refused and not context.gate_read_refused:
+    if False:
```

## Red

```
____________ test_a_refused_read_is_kept_by_the_tasks_continuation _____________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py:351: in test_a_refused_read_is_kept_by_the_tasks_continuation
    assert (go.error, gate_tools.SHARDS_PAST_CAP in go.text) == (True, True), go.text
E   AssertionError: {"key": "ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/final-go-9/commits/cccccccccccccccccccccccccccccccccccccccc/_gate/attempt-1/record.json"}
E   assert (False, False) == (True, True)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_refused_read_is_kept_by_the_tasks_continuation
============================== 1 failed in 0.92s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_refused_read_is_kept_by_the_tasks_continuation
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (a continuation drops the refusal).
- **real_path**: it drives the product's own code (gate_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: {"key": "ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/final-go-9/commits/cccccccccccccccccccccccccccccccccccccccc/_gate/attempt-1/record)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree e11753dc at a21d6448ca9cf3e92aa1869e1241d27fe0cd2f16 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
