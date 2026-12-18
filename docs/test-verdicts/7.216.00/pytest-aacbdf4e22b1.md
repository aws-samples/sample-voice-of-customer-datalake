---
item: 7.216.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_a_package_whose_notes_are_all_dropped_is_logged_with_its_run_and_why
digest: 1dd4a869f6d6f4c05015b97f01a3da3b52831923bcada2140913270718c9c459
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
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

A mapper's notes go under its task's package: the board's claim names the map's shard, which the brief takes as a plain repository path only (as do the tool server's environment and a continuation's saved brief), and write_notes writes under it whatever package the model types, saying so when it overrides. In the session path a shard's notes labelled the root `.` are its package's own, while a note citing only code outside the package is still dropped. The run's end logs a mapper task whose notes are not under its package's key, every fanned-out package left with no notes of its own, and a package whose notes were all dropped, with why.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_a_package_whose_notes_are_all_dropped_is_logged_with_its_run_and_why
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

The run's end never logs a package left with no notes (`if not batches:`). (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -321,1 +321,1 @@
-        if not notes[package]:
+        if not batches:
```

## Red

```
__ test_a_package_whose_notes_are_all_dropped_is_logged_with_its_run_and_why ___
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py:196: in test_a_package_whose_notes_are_all_dropped_is_logged_with_its_run_and_why
    assert [(r.__dict__['run_id'], r.__dict__['package'], r.__dict__['dropped']) for r in caplog.records
E   AssertionError: assert [] == [('01JD3R4NZX...itation': 1})]
E     
E     Right contains one more item: ('01JD3R4NZXQ7Y2W8K4M6P9T0AB', 'packages/web', {'citation': 1})
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_a_package_whose_notes_are_all_dropped_is_logged_with_its_run_and_why
============================== 1 failed in 0.93s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_a_package_whose_notes_are_all_dropped_is_logged_with_its_run_and_why
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

## Reasons

- **Tests the item.** A package whose own notes were all dropped is not drafted, and the run's end logs the run, the package and why.
- **Real path.** The real run's end (`understand_end._draft`) over the suite's moto table and workspace bucket.
- **Not a tautology.** The expected packages, keys, claims and log fields are the test's own literals, not values the code computed.
- **Fails on the break.** With the break (the run's end never logs a package left with no notes (`if not batches:`).), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.216.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
