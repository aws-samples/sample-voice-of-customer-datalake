---
item: 7.186.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_carry.py::test_the_approval_draft_keeps_v1s_documents_the_run_did_not_learn_again
digest: 8a41a92675a3c376c6373cd4c9a21bf351bd4277bd01e39f46dd602223f6f959
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A knowledge-base refresh keeps the previous version's documents its notes do not cover: a document no note of the package touches is v1's as it was (its claims, their citations, its flags), on both drafting paths through `publish_refresh`; a document the refresh learned something for is built wholly from its notes (people's edits aside), so a document it learned nothing for is never blanked.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_carry.py::test_the_approval_draft_keeps_v1s_documents_the_run_did_not_learn_again
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

`reduce_package` drops the previous version's documents (the keep branch never taken). (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -368,2 +368,2 @@
     for kind in KINDS:
-        if previous is not None and kind not in learned:
+        if False:
```

## Red

```
___ test_the_approval_draft_keeps_v1s_documents_the_run_did_not_learn_again ____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_carry.py:64: in test_the_approval_draft_keeps_v1s_documents_the_run_did_not_learn_again
    assert v2.pack.documents['test-strategy'] == (V1_TESTS,)
E   AssertionError: assert () == (Note(kind='t..., refused=0),)
E     
E     Right contains one more item: Note(kind='test-strategy', package='packages/web', claim='Tests sit beside the code.', citations=('packages/web/test/app.test.ts:1',), subject='tests', author='', refused=0)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_carry.py::test_the_approval_draft_keeps_v1s_documents_the_run_did_not_learn_again
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_carry.py::test_the_approval_draft_keeps_v1s_documents_the_run_did_not_learn_again
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

## Reasons

- **Tests the item.** The approval draft of a later run keeps v1's documents the run did not learn again, and its own for the one it did.
- **Real path.** The real understand run's end at approval over the suite's fake knowledge store, the store edge: v1 approved, then a later run's draft.
- **Not a tautology.** The expected notes, claims and flags are literals of the test, not values the code under test computed.
- **Fails on the break.** With the documents dropped, the draft's untouched document is empty (line 64).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded** by voc-eval/93 at voc-lead's carry of 7.173.00 as 7.186.00 (tree fc087806, at 642f9b29c): the same break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a): the test's file or a test file it imports from changed (7.216.00's new tests and helpers), which moved its digest; this test's body unchanged. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.186.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
