---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_a_folder_the_store_names_outside_the_listed_prefix_is_never_taken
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_a_folder_the_store_names_outside_the_listed_prefix_is_never_taken
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

a folder outside the prefix taken by its tail In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/coordinator.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/coordinator.py
@@ -162,2 +162,1 @@
-                    if (folder := str(item.get('Prefix', ''))).startswith(prefix)
-                    and name.fullmatch(folder[len(prefix):])]
+                    if name.fullmatch((folder := str(item.get('Prefix', '')))[len(prefix):])]
```

## Red

```
____ test_a_folder_the_store_names_outside_the_listed_prefix_is_never_taken ____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py:285: in test_a_folder_the_store_names_outside_the_listed_prefix_is_never_taken
    assert found == [f'{BASE}/hunter-1/']
E   AssertionError: assert ['ws/default/...ZZ/hunter-2/'] == ['ws/default/...AB/hunter-1/']
E     
E     Left contains one more item: 'ws/default/runs/ZZZZZZZZZZZZZZZZZZZZZZZZZZ/hunter-2/'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_a_folder_the_store_names_outside_the_listed_prefix_is_never_taken
============================== 1 failed in 0.88s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_a_folder_the_store_names_outside_the_listed_prefix_is_never_taken
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (a folder outside the prefix taken by its tail).
- **real_path**: it drives the product's own code (coordinator.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert ['ws/default/...ZZ/hunter-2/'] == ['ws/default/...AB/hunter-1/'])
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
