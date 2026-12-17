---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_refused_read_is_kept_by_the_tasks_continuation
digest: b30866cb3abc6fcc8f1c6b3ade6b013a3f8b9177b5135b0be33be4731a181fef
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 46489e50f90811404f99f38f46b82e12312cf818
tree: 2f0adac58e26357d6b5ea53988a193ba3ce8f14c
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
@@ -421,1 +421,1 @@
-    if isinstance(refused, str) and refused and not context.gate_read_refused:
+    if False:
```

## Red

```
____________ test_a_refused_read_is_kept_by_the_tasks_continuation _____________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py:290: in test_a_refused_read_is_kept_by_the_tasks_continuation
    assert (go.error, gate_tools.SHARDS_PAST_CAP in go.text) == (True, True), go.text
E   AssertionError: {"key": "ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/final-go-9/commits/cccccccccccccccccccccccccccccccccccccccc/_gate/attempt-1/record.json"}
E   assert (False, False) == (True, True)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_refused_read_is_kept_by_the_tasks_continuation
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_refused_read_is_kept_by_the_tasks_continuation
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 1.22s ===============================
```

```
============================== 1 passed in 1.32s ===============================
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
- **Judged again** by voc-eval2/1 on tree 2f0adac5 at 46489e50f90811404f99f38f46b82e12312cf818 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
