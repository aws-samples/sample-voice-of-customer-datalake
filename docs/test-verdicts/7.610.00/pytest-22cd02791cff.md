---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_a_shard_past_its_bytes_refuses_by_name_never_its_first_lines_as_the_whole
digest: 56ec1ef9f4953986de80d1e557983cdb47e846e09fd0aa8450dd0e137e79c351
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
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

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_a_shard_past_its_bytes_refuses_by_name_never_its_first_lines_as_the_whole
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

a shard past its bytes read in part (the old cut) In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
@@ -312,1 +312,1 @@
-        if len(raw) > MAX_SHARD_BYTES:
+        if False:
```

## Red

```
_ test_a_shard_past_its_bytes_refuses_by_name_never_its_first_lines_as_the_whole _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py:223: in test_a_shard_past_its_bytes_refuses_by_name_never_its_first_lines_as_the_whole
    assert (read.error, 'floors' in read.text) == (True, False)
E   assert (False, True) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_a_shard_past_its_bytes_refuses_by_name_never_its_first_lines_as_the_whole
============================== 1 failed in 0.88s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_a_shard_past_its_bytes_refuses_by_name_never_its_first_lines_as_the_whole
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (a shard past its bytes read in part (the old cut)).
- **real_path**: it drives the product's own code (gate_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (assert (False, True) == (True, False))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
