---
item: 7.210.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_document_learned_again_lists_the_claims_it_did_not_find_again
digest: 63fe3eadfd50ebe4349b0e71718277d8f5bdc763c36709f59c2ef6f1a376cd1f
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

A knowledge-base refresh's draft shows what it kept and dropped, for the approver only: a kept document names the version and commit its claims come from (carried through each refresh that keeps it again); a document learned again lists the previous version's machine claims it did not find again, under 'Dropped since version N' (never a person's edit, never a claim found again but flagged); a kept citation the refresh's commit no longer holds (a deleted file, a line past its end, checked against the run's files, within read bounds, the package's own paths only) is marked in its footnote. The marks survive pack.json (malformed ones dropped) and an edit, and none of it is in what agents receive.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_document_learned_again_lists_the_claims_it_did_not_find_again
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c86d8cde6, the carry's base.

## Break

No claim is ever listed as dropped. (Refitted at train 47's (A), 688a5a0a4: reduce_package now gathers the not-found-again claims as `gone` (through _renamed) and adds them with `dropped.extend(gone)`; that statement becomes `pass`, so no claim is ever listed as dropped.)

```diff
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -396,1 +396,1 @@
-            dropped.extend(gone)
+            pass
```

## Red

```
_____ test_a_document_learned_again_lists_the_claims_it_did_not_find_again _____
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py:71: in test_a_document_learned_again_lists_the_claims_it_did_not_find_again
    assert refreshed.dropped == (LOGGING,)
E   AssertionError: assert () == (Note(kind='c..., refused=0),)
E     
E     Right contains one more item: Note(kind='convention', package='packages/web', claim='One logger per module.', citations=('packages/web/src/app.ts:3',), subject='logging', author='', refused=0)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_document_learned_again_lists_the_claims_it_did_not_find_again
============================== 1 failed in 0.37s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_document_learned_again_lists_the_claims_it_did_not_find_again
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

## Reasons

- **Tests the item.** A document learned again lists the previous machine claims it did not find again.
- **Real path.** The real `reduce_package`, `render`, `apply_edits` and pack.json round trip over the test's literal notes; nothing mocked.
- **Not a tautology.** The expected versions, commits, claims, citations and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With nothing dropped, the list is empty (line 71).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.210.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
