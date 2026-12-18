---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_gate_record_keys_at_the_cap_exactly_are_read
digest: d9c98682de17660b8b51daa8f4c06a44ced7b10caf2cce0914d58fdf4ce306ba
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_gate_record_keys_at_the_cap_exactly_are_read
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

at the cap exactly refused In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/coordinator.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/coordinator.py
@@ -176,3 +176,3 @@
-        if len(found) > cap:
-            return None
-    return found
+        if len(found) >= cap:
+            return None
+    return found
```

## Red

```
______________ test_gate_record_keys_at_the_cap_exactly_are_read _______________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py:75: in test_gate_record_keys_at_the_cap_exactly_are_read
    assert (read.error, '"GO"' in read.text) == (False, True), read.text
E   AssertionError: read_gate_record refused: the run's gate runners hold more than 10000 keys under their records at this commit, so the newest record cannot be told and none is read: no GO can rest on this read.
E   assert (True, False) == (False, True)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_gate_record_keys_at_the_cap_exactly_are_read
============================== 1 failed in 0.66s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_gate_record_keys_at_the_cap_exactly_are_read
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (at the cap exactly refused).
- **real_path**: it drives the product's own code (coordinator.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: read_gate_record refused: the run's gate runners hold more than 10000 keys under their records at this commit, so the newest record ca)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
