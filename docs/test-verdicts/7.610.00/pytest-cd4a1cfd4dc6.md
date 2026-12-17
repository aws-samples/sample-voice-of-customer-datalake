---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_store_failing_in_a_read_again_at_the_go_refuses_that_go_alone[the gate record]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_store_failing_in_a_read_again_at_the_go_refuses_that_go_alone[the gate record]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.612.00 carry 82a246a34273c7d7828e0f5302f75ea0e30a893a (tree d1145a68), the gate's own pinned command. The author's tree was not edited.

## Break

`_read_again` (role_tools.py) re-raising a store's failure in the GO's read again bare, not as that GO's own refusal by the read's name. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
@@ -489,1 +489,2 @@
-        raise ValueError(f'a GO rests on {what} read again, and the read failed ({type(failed).__name__}): write the '
+        raise
+        raise ValueError(f'a GO rests on {what} read again, and the read failed ({type(failed).__name__}): write the '
```

## Red

```
_ test_a_store_failing_in_a_read_again_at_the_go_refuses_that_go_alone[the gate record] _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py:356: in test_a_store_failing_in_a_read_again_at_the_go_refuses_that_go_alone
    assert (failed.error, f'a GO rests on {read} read again, and the read failed (ConnectionError)' in failed.text) == (
E   AssertionError: write_gate_record refused: the store did not answer
E   assert (True, False) == (True, True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_store_failing_in_a_read_again_at_the_go_refuses_that_go_alone[the gate record]
============================== 1 failed in 1.00s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_store_failing_in_a_read_again_at_the_go_refuses_that_go_alone[the gate record]
============================== 1 passed in 0.83s ===============================
```

```
============================== 1 passed in 1.95s ===============================
```

```
============================== 1 passed in 2.54s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00 (the final go's reads made again)'s rules, the one the break above breaks (`_read_again` (role_tools.py) re-raising a store's failure in the GO's read again bare, not as that GO's own refusal by the read's name).
- **real_path**: it drives the product's own code (role_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its check that the GO was refused naming the gate record's read and its ConnectionError gets the store's own error instead. A second break, the store failure kept as a refusal (`gate_read_refused` set in that `except`), turns it red at its own check that nothing was kept and the store is unchanged.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
