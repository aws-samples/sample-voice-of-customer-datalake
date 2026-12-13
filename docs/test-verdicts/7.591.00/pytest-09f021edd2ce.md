---
item: 7.591.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestARestartDuringTheWalk::test_a_child_restarted_after_the_children_were_listed_has_its_seeds_walked_before_the_clear
digest: 9453616e19a414638468968996a1488cd4c6bf211842c9e06d5b2f6cc230dd2d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Part A's follow-up (the engineering bucket's erasure, 7.582.00's landing review; voc-lead's 12:03; TENETS.md D5): the two should-fixes its CHANGELOG named, voc-eval's test points and the validate fin…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestARestartDuringTheWalk::test_a_child_restarted_after_the_children_were_listed_has_its_seeds_walked_before_the_clear
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

The CHILD# rows are not read a second time before the clear, so a child restarted during the walk keeps its seeds. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -381,1 +381,1 @@
-    if not state.get(_RELISTED):
+    if False:  # voc-eval2 break
```

## Red

```
E   assert (False, True) == (False, False)
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestARestartDuringTheWalk::test_a_child_restarted_after_the_children_were_listed_has_its_seeds_walked_before_the_clear
============================== 1 failed in 1.36s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestARestartDuringTheWalk::test_a_child_restarted_after_the_children_were_listed_has_its_seeds_walked_before_the_clear
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 0.97s ===============================
```

## Reasons

- **tests_item**: the test pins one of part A's follow-up's rules, the one the break above breaks (the CHILD# rows are not read a second time before the clear, so a child restarted during the walk keeps its seeds.).
- **real_path**: it drives the product's own code (engineering_actors.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The assert (seeds['first'] in left, seeds['late'] in left) == (False, False) fails as (False, True): the late child's seed is never listed or deleted, and the job still completes and clears the META.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
