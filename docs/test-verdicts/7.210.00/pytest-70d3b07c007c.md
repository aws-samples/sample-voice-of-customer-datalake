---
item: 7.210.00
test: voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py::test_a_kept_citation_the_check_does_not_know_is_not_marked
digest: b7684c1a36072e54727544c5523e762976d8124d0e94c47441b6dad14011d065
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py::test_a_kept_citation_the_check_does_not_know_is_not_marked
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c86d8cde6, the carry's base.

## Break

A kept citation the check does not know (None) is marked stale too (`check(c) is False` loosened to `not check(c)`). (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -362,1 +362,1 @@
-        stale = tuple(c for c in cited if check(c) is False)
+        stale = tuple(c for c in cited if not check(c))
```

## Red

```
__________ test_a_kept_citation_the_check_does_not_know_is_not_marked __________
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py:41: in test_a_kept_citation_the_check_does_not_know_is_not_marked
    assert refreshed.stale == ()
E   AssertionError: assert ('aaaaaaaaaaa...aaaaaaaaaaa',) == ()
E     
E     Left contains one more item: 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py::test_a_kept_citation_the_check_does_not_know_is_not_marked
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py::test_a_kept_citation_the_check_does_not_know_is_not_marked
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

## Reasons

- **Tests the item.** A kept citation the check does not know is not marked stale.
- **Real path.** The real `reduce_package` over literal notes.
- **Not a tautology.** The expected answers and counts are literals of the test.
- **Fails on the break.** With unknown citations marked, `stale` is not empty (line 41).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.210.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
