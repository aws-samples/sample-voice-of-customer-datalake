---
item: 7.210.00
test: voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py::test_a_files_last_line_counts_without_a_final_newline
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py::test_a_files_last_line_counts_without_a_final_newline
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c86d8cde6, the carry's base.

## Break

`line_count` counts newlines, so a last line without one is not counted.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/mapper.py b/voc-datalake/lambda/engineering/knowledge/mapper.py
--- a/voc-datalake/lambda/engineering/knowledge/mapper.py
+++ b/voc-datalake/lambda/engineering/knowledge/mapper.py
@@ -41,7 +41,7 @@
 
 def line_count(text: str) -> int:
     """How many lines ``text`` has as the mapper numbers them (``_lines``): the last line a citation of it may name."""
-    return len(_lines(text))
+    return text.count('\n')
 
 
 def _lines(text: str) -> list[str]:
```

## Red

```
____________ test_a_files_last_line_counts_without_a_final_newline _____________
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py:45: in test_a_files_last_line_counts_without_a_final_newline
    assert [line_count(''), line_count('a'), line_count('a\nb'), line_count('a\nb\n'), line_count('a\r\nb\r\n')] == [
E   assert [0, 0, 1, 2, 2] == [0, 1, 2, 2, 2]
E     
E     At index 1 diff: 0 != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py::test_a_files_last_line_counts_without_a_final_newline
============================== 1 failed in 0.38s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py::test_a_files_last_line_counts_without_a_final_newline
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.35s ===============================
```

## Reasons

- **Tests the item.** A file's last line counts though it has no final newline.
- **Real path.** The real `mapper.line_count`.
- **Not a tautology.** The expected answers and counts are literals of the test.
- **Fails on the break.** With newlines counted, 'a' counts 0 (line 45).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.210.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
