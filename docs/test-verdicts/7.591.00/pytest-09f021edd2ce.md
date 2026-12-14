---
item: 7.591.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestARestartDuringTheWalk::test_a_child_restarted_after_the_children_were_listed_has_its_seeds_walked_before_the_clear
digest: 95ed9ee9dee1965161b61ee0aa32a202443a25db1620e99a6b4254d3d6464e3e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: bfc3132ef
tree: 72d3a5c65a37805eadef251570697252825fe939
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
@@ -398,1 +398,1 @@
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
============================== 1 failed in 0.74s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestARestartDuringTheWalk::test_a_child_restarted_after_the_children_were_listed_has_its_seeds_walked_before_the_clear
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.88s ===============================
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
- **Judged again** by voc-eval2/1 on tree 72d3a5c6 at bfc3132ef (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
