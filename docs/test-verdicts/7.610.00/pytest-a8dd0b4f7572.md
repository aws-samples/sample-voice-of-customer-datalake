---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_shards_at_their_cap_exactly_are_read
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_shards_at_their_cap_exactly_are_read
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

at the shards' cap refused In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
@@ -338,1 +338,1 @@
-    if len(listed) > MAX_SHARDS:
+    if len(listed) >= MAX_SHARDS:
```

## Red

```
__________________ test_shards_at_their_cap_exactly_are_read ___________________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py:214: in test_shards_at_their_cap_exactly_are_read
    assert not read.error, read.text
E   AssertionError: read_findings refused: the run holds more than 2000 findings shards at this commit, so the findings cannot all be read and none is: no GO can rest on this read.
E   assert not True
E    +  where True = ToolResult(text='read_findings refused: the run holds more than 2000 findings shards at this commit, so the findings cannot all be read and none is: no GO can rest on this read.', error=True, finished=None, checkpoint=None, paused=False).error
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_shards_at_their_cap_exactly_are_read
============================== 1 failed in 0.89s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_shards_at_their_cap_exactly_are_read
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (at the shards' cap refused).
- **real_path**: it drives the product's own code (gate_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: read_findings refused: the run holds more than 2000 findings shards at this commit, so the findings cannot all be read and none is: no)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
