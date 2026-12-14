---
item: 7.582.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestHandedOverEveryStep::test_one_row_and_one_version_a_page_resumes_every_stage_of_the_objects
digest: 95ed9ee9dee1965161b61ee0aa32a202443a25db1620e99a6b4254d3d6464e3e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

The engineering bucket's erasure, part A (the owner's "Build it first", 2026-12-12; the Mac's answers of 2026-12-13 under the owner's "decide as recommended"; TENETS.md D5): an erasure by email delet…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestHandedOverEveryStep::test_one_row_and_one_version_a_page_resumes_every_stage_of_the_objects
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

after the first CHILD# page the children are marked all read, so a later page of children is never read.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -394,7 +394,7 @@
         children = [found.group(1) for row in rows if (found := _CHILD.fullmatch(str(row.get('sk') or '')))]
         return {**part, REACHED_OBJECTS: {**state, 'prefixes': [engineering_objects.seed_prefix(walked, child)
                                                         for child in children],
-                                  'children': following is None, 'from': following}}
+                                  'children': True, 'from': following}}  # voc-eval break
     if not state.get(_RELISTED):
         # (7.582.00's landing review) A restart that landed since the children were read made a child whose seeds hold
         # this run's steering: they are read again just before the clear, and a new one's seeds go first (one already
```

## Red

```
E   assert False
E    +  where False = any(<generator object TestHandedOverEveryStep.test_one_row_and_one_version_a_page_resumes_every_stage_of_the_objects.<locals>.<genexpr> at 0xe960f8ea5a80>)
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestHandedOverEveryStep::test_one_row_and_one_version_a_page_resumes_every_stage_of_the_objects
============================== 1 failed in 1.10s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestHandedOverEveryStep::test_one_row_and_one_version_a_page_resumes_every_stage_of_the_objects
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

## Reasons

- **Tests the item.** One row and one version a page resumes every stage of the objects.
- **Real path.** The real retention handler's engineering objects walk (lambda/jobs/retention/engineering_objects.py, engineering_actors.py) runs over moto's tables and versioned bucket; only the clock is a stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (after the first CHILD# page the children are marked all read, so a later page of children is never read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.582.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on bee37161e (as 7.604.00, working), on this same break or its refit.
- **Re-recorded** by voc-eval2/1 at bfc3132ef as 7.582.00, taken for voc-eval/248 (voc-lead's 01:23 (12-14), which gave voc-eval2 the moved verdicts in the files 7.593.00 touches): a later carry or train 59's 7.593.00 edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 72d3a5c6 at bfc3132ef (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
